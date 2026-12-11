"""Shared helpers: login / role checks, formatting, notifications, WhatsApp links, distance."""
import math
import re
from datetime import date, datetime
from functools import wraps
from urllib.parse import quote

from flask import abort, flash, g, jsonify, redirect, request, session, url_for

import config
import db
from .constants import CATEGORY_KEYWORDS, PLACES, UNITS

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ------------------------------------------------------------------ users
def current_user():
    """Full user row for the logged-in person (cached for the request), or None."""
    if "fc_user" not in g:
        uid = session.get("user_id")
        g.fc_user = None
        if uid:
            g.fc_user = db.get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    return g.fc_user


def is_admin(user=None):
    user = user or current_user()
    return bool(user and user["email"].lower() in config.ADMIN_EMAILS)


def wants_json():
    return request.path.startswith("/farmconnect/api/") or request.is_json


def login_required(view):
    @wraps(view)
    def wrapped(*a, **k):
        if not current_user():
            if wants_json():
                return jsonify(error="Please log in to continue."), 401
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login", next=request.full_path.rstrip("?")))
        return view(*a, **k)
    return wrapped


def role_required(role):
    def deco(view):
        @wraps(view)
        @login_required
        def wrapped(*a, **k):
            u = current_user()
            if u["role"] != role:
                if wants_json():
                    return jsonify(error=f"This is only available to {role}s."), 403
                abort(403)
            return view(*a, **k)
        return wrapped
    return deco


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*a, **k):
        if not is_admin():
            abort(403)
        return view(*a, **k)
    return wrapped


# ------------------------------------------------------------------ numbers, dates, text
def to_float(value, default=None):
    try:
        v = float(str(value).replace(",", "").strip())
        return v if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def parse_date(value):
    try:
        return datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def clean(text, limit):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", (text or "").strip())[:limit]


def to_kg(quantity, unit):
    return quantity * UNITS.get(unit, 1.0)


def from_kg(kg, unit):
    return kg / UNITS.get(unit, 1.0)


def fmt_qty(kg):
    """Show kilograms in a friendly unit."""
    if kg >= 1000:
        return f"{kg / 1000:g} tonne"
    return f"{kg:g} kg"


def inr(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "-"
    whole, frac = f"{value:,.2f}".split(".")
    # Indian digit grouping (12,34,567)
    digits = whole.replace(",", "")
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        digits = ",".join(parts + [tail])
    return "₹" + digits + ("" if frac == "00" else "." + frac)


def category_for(name):
    n = (name or "").lower()
    for cat, words in CATEGORY_KEYWORDS.items():
        if any(w in n for w in words):
            return cat
    return ""


# ------------------------------------------------------------------ places
def distance_km(a, b):
    """Straight-line distance between two place names from PLACES, or None if either is unknown."""
    if a not in PLACES or b not in PLACES:
        return None
    (la1, lo1), (la2, lo2) = PLACES[a], PLACES[b]
    p1, p2 = math.radians(la1), math.radians(la2)
    dphi, dlmb = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return round(6371 * 2 * math.asin(math.sqrt(h)))


# ------------------------------------------------------------------ WhatsApp
def normalize_phone(raw):
    """Return a 12-digit Indian mobile number (91XXXXXXXXXX) or '' when it is not valid."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return "91" + digits
    return ""


def whatsapp_url(person, message):
    """Click-to-chat link. Only produced when the person gave a valid number AND agreed to be contacted."""
    if not person or not person["phone"] or not person["share_phone"]:
        return None
    return f"https://wa.me/{person['phone']}?text={quote(message)}"


# ------------------------------------------------------------------ notifications / conversations
def notify(conn, user_id, text, link=""):
    conn.execute("INSERT INTO fc_notifications (user_id, text, link) VALUES (?, ?, ?)", (user_id, text, link))


def get_conversation(conn, farmer_id, buyer_id, product_id=None):
    row = conn.execute(
        "SELECT * FROM fc_conversations WHERE farmer_id=? AND buyer_id=? AND product_id IS ?",
        (farmer_id, buyer_id, product_id)).fetchone()
    if row:
        return row
    cur = conn.execute("INSERT INTO fc_conversations (farmer_id, buyer_id, product_id) VALUES (?, ?, ?)",
                       (farmer_id, buyer_id, product_id))
    return conn.execute("SELECT * FROM fc_conversations WHERE id=?", (cur.lastrowid,)).fetchone()


def add_message(conn, conversation_id, sender_id, body, kind="text", price=None, quantity=None):
    cur = conn.execute(
        "INSERT INTO fc_messages (conversation_id, sender_id, kind, body, price, quantity) VALUES (?,?,?,?,?,?)",
        (conversation_id, sender_id, kind, body, price, quantity))
    conn.execute("UPDATE fc_conversations SET last_message_at = datetime('now') WHERE id = ?", (conversation_id,))
    return cur.lastrowid


def system_message(conn, farmer_id, buyer_id, product_id, body):
    """Order / request events are also written into the chat, so everything about a deal is in one place."""
    conv = get_conversation(conn, farmer_id, buyer_id, product_id)
    add_message(conn, conv["id"], None, body, kind="system")
    return conv


def initials(name):
    parts = (name or "?").split()
    return (parts[0][:1] + (parts[-1][:1] if len(parts) > 1 else "")).upper()
