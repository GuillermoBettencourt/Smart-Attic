"""Smart Attic web server: receives sensor data and serves the dashboard."""
import argparse
import logging
import math
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory

import config
from email_sender import Alerter
from temperature_humidity_to_json import ReadingStore

WINDOW_MINUTES = 30
MAX_CAPTURES_SHOWN = 12
UNITS = {"temperature": "°C", "humidity": "%"}


def is_number(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def create_app(data_dir=config.DATA_DIR, demo=False):
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

    captures = Path(data_dir).resolve() / "captures"
    captures.mkdir(parents=True, exist_ok=True)
    store = ReadingStore(Path(data_dir) / "readings.json")
    alerter = Alerter(enabled=not demo)
    security = {"enabled": True}
    app.extensions["attic"] = {"store": store, "captures": captures,
                               "security": security}

    @app.get("/")
    def home():
        return render_template("index.html", demo=demo)

    @app.get("/api/state")
    def state():
        """Everything the dashboard needs, in one request."""
        files = sorted((f.name for f in captures.iterdir()
                        if f.suffix in {".jpg", ".svg"}), reverse=True)
        return jsonify({
            "securityEnabled": security["enabled"],
            "limits": config.LIMITS,
            "windowMinutes": WINDOW_MINUTES,
            "readings": store.recent(WINDOW_MINUTES),
            "captures": files[:MAX_CAPTURES_SHOWN],
        })

    @app.get("/captures/<path:name>")
    def capture(name):
        return send_from_directory(captures, name)

    @app.post("/api/security")
    def set_security():
        enabled = (request.get_json(silent=True) or {}).get("enabled")
        if not isinstance(enabled, bool):
            return jsonify({"error": "'enabled' must be true or false"}), 400
        security["enabled"] = enabled
        return jsonify({"securityEnabled": enabled})

    # --- Called by the Raspberry Pis ---

    @app.get("/get_security_status")
    def get_security_status():
        return jsonify({"isEnabled": security["enabled"]})

    @app.post("/th_data")
    def submit_reading():
        data = request.get_json(silent=True) or {}
        reading = {metric: data.get(metric) for metric in config.LIMITS}
        if not all(is_number(v) for v in reading.values()):
            return jsonify({"error": "temperature and humidity must be numbers"}), 400

        store.add(**reading)
        if security["enabled"]:
            for metric, value in reading.items():
                low, high = config.LIMITS[metric]
                if not low <= value <= high:
                    alerter.alert(metric, f"Unusual {metric} in your attic: "
                                          f"{value} {UNITS[metric]}")
        return jsonify({"message": "Reading saved"})

    @app.post("/intruder_detected")
    def intruder_detected():
        if not security["enabled"]:
            return jsonify({"message": "Security is disabled"})
        image = request.files.get("image")
        if image is None:
            return jsonify({"error": "missing 'image' file"}), 400
        # Never trust the uploaded filename: always generate our own
        path = captures / f"{datetime.now():%Y-%m-%d_%H-%M-%S}.jpg"
        image.save(path)
        alerter.alert("intruder", "Movement was detected in your attic.", photo=path)
        return jsonify({"message": "Capture saved"})

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true",
                        help="simulate the sensors and camera; no hardware needed")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)

    if args.demo:
        import demo
        folder = tempfile.mkdtemp(prefix="smart-attic-")
        try:
            app = create_app(folder, demo=True)
            demo.start(app)
            app.run(host="127.0.0.1", port=config.PORT)
        finally:
            # The simulator may still be writing, so don't fail on leftovers
            shutil.rmtree(folder, ignore_errors=True)
    else:
        create_app().run(host=config.HOST, port=config.PORT)


if __name__ == "__main__":
    main()
