"""SMTP delivery and verification-link construction."""

import os
import smtplib
import urllib.parse
from email.message import EmailMessage

try:
    from . import settings
except ImportError:
    import settings


def mail_ready():
    return bool(os.environ.get("TALLY_SMTP_HOST") and os.environ.get("TALLY_SMTP_FROM"))


def send_email(to, subject, body):
    host = os.environ.get("TALLY_SMTP_HOST", "")
    sender = os.environ.get("TALLY_SMTP_FROM", "")
    if not host or not sender:
        raise RuntimeError("電郵服務尚未設定")
    port = int(os.environ.get("TALLY_SMTP_PORT", "587"))
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    cls = smtplib.SMTP_SSL if port == 465 else smtplib.SMTP
    with cls(host, port, timeout=20) as smtp:
        if port != 465 and os.environ.get("TALLY_SMTP_STARTTLS", "1") == "1":
            smtp.starttls()
        user = os.environ.get("TALLY_SMTP_USER", "")
        if user:
            smtp.login(user, os.environ.get("TALLY_SMTP_PASSWORD", ""))
        smtp.send_message(msg)


def verify_url(token):
    return settings.ORIGIN + "/app?" + urllib.parse.urlencode({"verify": token})
