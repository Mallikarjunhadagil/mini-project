"""One-time passwords (6 digits). Stored as an HMAC hash, valid 10 minutes, 5 tries, one use, rate limited."""
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import config
from services import messaging

TTL_MIN, MAX_TRIES, RESEND_SECONDS, MAX_PER_HOUR = 10, 5, 45, 5
log_dev = os.getenv("DEV_SHOW_OTP") == "1" and not (os.getenv("RENDER") or os.getenv("PRODUCTION") == "1")


def _hash(user_id, purpose, code):
    key = config.SECRET_KEY.encode()
    return hmac.new(key, f"{user_id}|{purpose}|{code}".encode(), hashlib.sha256).hexdigest()


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def issue(conn, user_id, purpose, channel, target):
    """Create and send a code. Returns (ok, message). The code itself is never returned or logged (except DEV_SHOW_OTP=1 locally)."""
    last = conn.execute("SELECT created_at FROM otp_codes WHERE user_id=? AND purpose=? ORDER BY id DESC LIMIT 1", (user_id, purpose)).fetchone()
    if last and _now() - datetime.fromisoformat(last["created_at"].replace(" ", "T")) < timedelta(seconds=RESEND_SECONDS):
        return False, f"Please wait {RESEND_SECONDS} seconds before asking for another code."
    hour = (_now() - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    if conn.execute("SELECT COUNT(*) FROM otp_codes WHERE user_id=? AND purpose=? AND created_at > ?", (user_id, purpose, hour)).fetchone()[0] >= MAX_PER_HOUR:
        return False, "Too many codes requested. Please try again in an hour."
    code = f"{secrets.randbelow(1_000_000):06d}"
    text = f"Your Farm Assistant code is {code}. It is valid for {TTL_MIN} minutes. Never share it with anyone."
    if channel == "email":
        ok, why = messaging.send_email(target, "Your Farm Assistant verification code", text)
    else:
        ok, why = messaging.send_sms(target, text)
    if not ok:
        return False, why
    if log_dev:
        print(f"[DEV ONLY] OTP for user {user_id} ({purpose}): {code}")
    conn.execute("UPDATE otp_codes SET used=1 WHERE user_id=? AND purpose=? AND used=0", (user_id, purpose))
    conn.execute("INSERT INTO otp_codes (user_id, purpose, target, code_hash, expires_at, created_at) VALUES (?,?,?,?,?,?)",
                 (user_id, purpose, target, _hash(user_id, purpose, code),
                  (_now() + timedelta(minutes=TTL_MIN)).strftime("%Y-%m-%d %H:%M:%S"), _now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    return True, "Code sent."


def verify(conn, user_id, purpose, code, target=None):
    """True only for the newest unused, unexpired code with fewer than MAX_TRIES wrong guesses."""
    row = conn.execute("SELECT * FROM otp_codes WHERE user_id=? AND purpose=? AND used=0 ORDER BY id DESC LIMIT 1", (user_id, purpose)).fetchone()
    if not row or row["expires_at"] < _now().strftime("%Y-%m-%d %H:%M:%S"):
        return False
    if target is not None and row["target"] != target:
        return False
    if row["attempts"] >= MAX_TRIES:
        conn.execute("UPDATE otp_codes SET used=1 WHERE id=?", (row["id"],))
        conn.commit()
        return False
    good = hmac.compare_digest(row["code_hash"], _hash(user_id, purpose, (code or "").strip()))
    conn.execute("UPDATE otp_codes SET attempts = attempts + 1, used = ? WHERE id=?", (1 if good else 0, row["id"]))
    conn.commit()
    return good
