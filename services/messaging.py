"""Send email and SMS to users. Nothing is sent unless the keys are set in the environment (.env / Render dashboard).

Email (free option): any SMTP server, e.g. Gmail with an "app password":
    SMTP_HOST=smtp.gmail.com  SMTP_PORT=587  SMTP_USER=you@gmail.com  SMTP_PASSWORD=<app password>  SMTP_FROM=you@gmail.com
SMS (needs an account with a provider; most Indian providers also need DLT registration, so check their rules):
    SMS_PROVIDER=fast2sms  FAST2SMS_API_KEY=...        or        SMS_PROVIDER=twilio  TWILIO_SID=...  TWILIO_TOKEN=...  TWILIO_FROM=+1...
Secrets are read only from the environment and are never logged.
"""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

import requests

log = logging.getLogger("messaging")


def _env(name):
    return os.getenv(name, "").strip()


def email_configured():
    return bool(_env("SMTP_HOST") and _env("SMTP_USER") and _env("SMTP_PASSWORD"))


def sms_configured():
    p = _env("SMS_PROVIDER").lower()
    if p == "fast2sms":
        return bool(_env("FAST2SMS_API_KEY"))
    if p == "twilio":
        return bool(_env("TWILIO_SID") and _env("TWILIO_TOKEN") and _env("TWILIO_FROM"))
    return False


def send_email(to, subject, body):
    """Returns (ok, reason). Never raises."""
    if not email_configured():
        return False, "Email sending is not set up on this server."
    msg = EmailMessage()
    msg["From"] = _env("SMTP_FROM") or _env("SMTP_USER")
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    try:
        host, port = _env("SMTP_HOST"), int(_env("SMTP_PORT") or 587)
        ctx = ssl.create_default_context()
        if port == 465:
            with smtplib.SMTP_SSL(host, port, context=ctx, timeout=15) as s:
                s.login(_env("SMTP_USER"), _env("SMTP_PASSWORD"))
                s.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=15) as s:
                s.starttls(context=ctx)
                s.login(_env("SMTP_USER"), _env("SMTP_PASSWORD"))
                s.send_message(msg)
        return True, ""
    except Exception as exc:   # noqa: BLE001 - message only, no credentials
        log.warning("email failed: %s", type(exc).__name__)
        return False, "The email could not be sent."


def send_sms(phone, text):
    """phone: 10-digit Indian mobile or +CC number. Returns (ok, reason). Never raises."""
    if not sms_configured():
        return False, "SMS sending is not set up on this server."
    digits = "".join(ch for ch in phone if ch.isdigit())
    provider = _env("SMS_PROVIDER").lower()
    try:
        if provider == "fast2sms":
            r = requests.post("https://www.fast2sms.com/dev/bulkV2", timeout=15,
                              headers={"authorization": _env("FAST2SMS_API_KEY")},
                              data={"route": "q", "message": text, "numbers": digits[-10:], "flash": 0})
            return (r.ok and bool(r.json().get("return"))), ("" if r.ok else "The SMS could not be sent.")
        r = requests.post(f"https://api.twilio.com/2010-04-01/Accounts/{_env('TWILIO_SID')}/Messages.json", timeout=15,
                          auth=(_env("TWILIO_SID"), _env("TWILIO_TOKEN")),
                          data={"From": _env("TWILIO_FROM"), "To": "+91" + digits[-10:] if len(digits) == 10 else "+" + digits, "Body": text})
        return r.ok, ("" if r.ok else "The SMS could not be sent.")
    except Exception as exc:   # noqa: BLE001
        log.warning("sms failed: %s", type(exc).__name__)
        return False, "The SMS could not be sent."
