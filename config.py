"""All settings come from environment variables (or a local .env file)."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Web server
HOST = os.getenv("ATTIC_HOST", "127.0.0.1")
PORT = int(os.getenv("ATTIC_PORT", "5000"))
DATA_DIR = Path(os.getenv("ATTIC_DATA_DIR", Path(__file__).parent / "instance"))

# Readings outside these ranges trigger an alert
LIMITS = {
    "temperature": (10, 30),
    "humidity": (30, 60),
}

# Email alerts (disabled until all three are set)
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
ALERT_RECIPIENT = os.getenv("ALERT_RECIPIENT", "")
ALERT_COOLDOWN_SECONDS = int(os.getenv("ALERT_COOLDOWN_SECONDS", "900"))

# Used by the Raspberry Pi clients
SERVER_URL = os.getenv("SERVER_URL", "http://127.0.0.1:5000").rstrip("/")
CAMERA_URL = os.getenv("CAMERA_URL", "http://127.0.0.1:8080").rstrip("/")
