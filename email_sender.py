"""Email alerts, with a cooldown so one hot afternoon isn't 500 emails."""
import logging
import smtplib
import time
from email.message import EmailMessage

import config

log = logging.getLogger(__name__)


class Alerter:
    def __init__(self, enabled=True, cooldown=config.ALERT_COOLDOWN_SECONDS):
        self.enabled = enabled and all(
            (config.SMTP_USER, config.SMTP_PASSWORD, config.ALERT_RECIPIENT))
        self.cooldown = cooldown
        self._last_sent = {}

    def alert(self, kind, text, photo=None):
        """Send an alert unless one of the same kind went out recently."""
        now = time.monotonic()
        last = self._last_sent.get(kind)
        if last is not None and now - last < self.cooldown:
            return False
        self._last_sent[kind] = now
        log.warning("ALERT: %s", text)
        if self.enabled:
            self._send(text, photo)
        return True

    def _send(self, text, photo):
        message = EmailMessage()
        message["From"] = config.SMTP_USER
        message["To"] = config.ALERT_RECIPIENT
        message["Subject"] = "Smart Attic alert"
        message.set_content(text)
        if photo:
            message.add_attachment(photo.read_bytes(), maintype="image",
                                   subtype="jpeg", filename=photo.name)
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as smtp:
                smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException):
            log.exception("Could not send alert email")
