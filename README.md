# Smart Attic

A small IoT system that watches over an attic. It tracks temperature and humidity, photographs anything that moves, and emails you when something is wrong.

Built in 2023 for the Intelligent Ambient course at Instituto Superior Técnico, with two Raspberry Pis and an old Android phone as the camera. Later refreshed with a new dashboard and a demo mode.

## Try it without hardware

Demo mode simulates the sensors and the camera. You need Python 3.9 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python server.py --demo
```

Then open <http://127.0.0.1:5000>. On macOS, AirPlay Receiver may already use port 5000; if so, run `ATTIC_PORT=5050 python server.py --demo`.

## How it works

```mermaid
flowchart LR
    DHT[DHT11 sensor] --> Pi1[Raspberry Pi 1]
    PIR[Motion sensor] --> Pi2[Raspberry Pi 2]
    Phone[Android phone camera] --> Pi2
    Pi1 -- readings every 10 s --> Server[Flask server]
    Pi2 -- photo on motion --> Server
    Server --> Dashboard[D3 dashboard]
    Server -- alerts --> Email
```

- **Climate:** readings outside 10–30 °C or 30–60 % humidity trigger an email.
- **Motion:** the Pi turns on the phone's flash, grabs a frame and sends it to the server, which emails the photo.
- **Security switch:** turning it off in the dashboard pauses captures and alerts.
- **Cooldown:** each kind of alert is sent at most once every 15 minutes.

## Run it for real

### Server

Install as above, then copy `.env.example` to `.env` and fill it in. Email alerts are optional and need a [Gmail app password](https://support.google.com/accounts/answer/185833).

```bash
python server.py
```

The server has no login, so keep it on a trusted home network.

### Raspberry Pis

On each Pi, clone this repository, run `pip install -r requirements-pi.txt` in a virtual environment, and create a `.env` with `SERVER_URL` (and `CAMERA_URL` on the second Pi).

| | Sensor | Power | Data pin | Run |
|---|---|---|---|---|
| **Pi 1** | DHT11 | 3.3 V or 5 V | GPIO 17 (pin 11) | `python read_temperature_humidity.py` |
| **Pi 2** | PIR motion | 5 V | GPIO 12 (pin 32) | `python camera_client.py` |

For the camera, install [IP Webcam](https://play.google.com/store/apps/details?id=com.pas.webcam) on an Android phone on the same network, start its server, and use the address it shows as `CAMERA_URL`.

## Tests

```bash
pip install pytest
pytest
```

## License

[MIT](LICENSE)
