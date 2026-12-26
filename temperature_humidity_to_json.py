"""Stores sensor readings in a small JSON file."""
import json
import os
import threading
from datetime import datetime, timedelta

MAX_READINGS = 5000


class ReadingStore:
    def __init__(self, path):
        self.path = path
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._readings = json.loads(path.read_text()) if path.exists() else []

    def add(self, temperature, humidity, when=None):
        when = when or datetime.now().astimezone()
        with self._lock:
            self._readings.append({
                "time": when.isoformat(timespec="seconds"),
                "temperature": temperature,
                "humidity": humidity,
            })
            self._readings = self._readings[-MAX_READINGS:]
            # Write to a temp file first so a crash can't leave half a file behind
            temp = self.path.with_suffix(".tmp")
            temp.write_text(json.dumps(self._readings))
            os.replace(temp, self.path)

    def recent(self, minutes):
        cutoff = datetime.now().astimezone() - timedelta(minutes=minutes)
        with self._lock:
            return [r for r in self._readings
                    if datetime.fromisoformat(r["time"]) >= cutoff]
