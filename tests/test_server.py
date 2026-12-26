import io
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from email_sender import Alerter  # noqa: E402
from server import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    # demo=True guarantees that tests never send email
    return create_app(tmp_path, demo=True).test_client()


def test_reading_shows_up_on_dashboard(client):
    assert client.post("/th_data", json={"temperature": 21.5, "humidity": 45}).status_code == 200
    reading = client.get("/api/state").json["readings"][0]
    assert (reading["temperature"], reading["humidity"]) == (21.5, 45)


@pytest.mark.parametrize("body", [{}, {"temperature": "hot", "humidity": 4}, {"temperature": 20}])
def test_bad_reading_is_rejected(client, body):
    assert client.post("/th_data", json=body).status_code == 400
    assert client.get("/api/state").json["readings"] == []


def send_photo(client):
    return client.post("/intruder_detected", data={"image": (io.BytesIO(b"jpeg"), "../../evil.py")})


def test_capture_is_saved_under_a_generated_name(client):
    assert send_photo(client).status_code == 200
    [name] = client.get("/api/state").json["captures"]
    assert name.endswith(".jpg") and "evil" not in name
    assert client.get(f"/captures/{name}").data == b"jpeg"


def test_no_captures_while_security_is_off(client):
    client.post("/api/security", json={"enabled": False})
    assert client.get("/get_security_status").json == {"isEnabled": False}
    send_photo(client)
    assert client.get("/api/state").json["captures"] == []


def test_alerts_have_a_cooldown_per_kind():
    alerter = Alerter(enabled=False, cooldown=60)
    assert alerter.alert("temperature", "hot")
    assert not alerter.alert("temperature", "still hot")
    assert alerter.alert("intruder", "someone is here")
