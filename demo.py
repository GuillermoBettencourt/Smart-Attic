"""Simulated sensors and camera, so the dashboard runs without any hardware."""
import math
import random
import threading
import time
from datetime import datetime, timedelta

READING_SECONDS = 5
INTRUDER_SECONDS = 60

FRAME = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400">
<rect width="640" height="400" fill="#10151a"/>
<path d="M0 400V210L320 20l320 190v190z" fill="#1b242c"/>
<path d="M320 20v380M160 115v285M480 115v285M0 330h640" stroke="#2c3944" stroke-width="8"/>
<circle cx="320" cy="150" r="38" fill="#9fc3d9"/>
<path d="M320 150L120 400h400z" fill="#9fc3d9" opacity=".12"/>
<rect x="60" y="290" width="110" height="80" fill="#33424e"/>
<rect x="500" y="270" width="90" height="100" fill="#33424e"/>
<g transform="translate({x} 330)" fill="#05080a">
<ellipse rx="46" ry="26"/><circle cx="48" cy="-22" r="19"/>
<path d="M34-32l4-20 12 14zM50-38l12-14 4 20zM-40-4q-44-20-30-62l8 4q-8 34 30 44z"/>
<circle cx="44" cy="-24" r="3" fill="#d8f26e"/><circle cx="56" cy="-24" r="3" fill="#d8f26e"/>
</g>
<text x="20" y="36" fill="#cfd8de" font-family="monospace" font-size="18">SIMULATED CAPTURE</text>
</svg>"""


def reading_at(when):
    """Slow waves plus noise; the peaks cross the alert limits now and then."""
    t = when.timestamp() / 60
    temperature = 26 + 5 * math.sin(t / 5) + random.uniform(-0.3, 0.3)
    humidity = 50 - 12 * math.sin(t / 5 + 0.6) + random.uniform(-0.8, 0.8)
    return round(temperature, 1), round(humidity, 1)


def save_capture(folder, when):
    path = folder / f"{when:%Y-%m-%d_%H-%M-%S}.svg"
    path.write_text(FRAME.format(x=random.randint(220, 420)))


def start(app):
    attic = app.extensions["attic"]
    now = datetime.now().astimezone()
    for seconds in range(29 * 60, 0, -30):
        when = now - timedelta(seconds=seconds)
        attic["store"].add(*reading_at(when), when=when)
    for minutes in (24, 11, 3):
        save_capture(attic["captures"], now - timedelta(minutes=minutes))

    def loop():
        client = app.test_client()
        last_capture = time.monotonic()
        while True:
            temperature, humidity = reading_at(datetime.now())
            client.post("/th_data", json={"temperature": temperature,
                                          "humidity": humidity})
            if time.monotonic() - last_capture > INTRUDER_SECONDS:
                last_capture = time.monotonic()
                if attic["security"]["enabled"]:
                    save_capture(attic["captures"], datetime.now())
            time.sleep(READING_SECONDS)

    threading.Thread(target=loop, daemon=True).start()
