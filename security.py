"""Security layer: CSRF protection, response headers, rate limiting / lockout, password policy, audit log."""
import hmac
import re
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import timedelta

from flask import abort, g, jsonify, request, session
from werkzeug.security import generate_password_hash

import db

EXEMPT_PATHS = ("/internal/", "/socket.io")      # machine-to-machine (own secret token) / websocket transport
COMMON = {"password", "password1", "12345678", "123456789", "qwerty123", "farmer123", "iloveyou1", "abc12345", "welcome1", "admin123"}
_DUMMY_HASH = generate_password_hash(secrets.token_hex(8))

_hits, _lock = defaultdict(deque), threading.Lock()


def too_many(key, limit, window_s, count=True):
    """Sliding-window counter (per process). True when `key` has already used up `limit` tries in the last window_s seconds."""
    now = time.time()
    with _lock:
        q = _hits[key]
        while q and q[0] < now - window_s:
            q.popleft()
        blocked = len(q) >= limit
        if count and not blocked:
            q.append(now)
        return blocked


def reset(key):
    with _lock:
        _hits.pop(key, None)


def client_ip():
    return request.remote_addr or "?"


def dummy_check(password):
    """Spend the same time whether or not the email exists, so response time does not reveal registered emails."""
    from werkzeug.security import check_password_hash
    check_password_hash(_DUMMY_HASH, password or "")


def password_problem(pw):
    if len(pw) < 8:
        return "The password needs at least 8 characters."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "The password needs at least one letter and one number."
    if pw.lower() in COMMON:
        return "That password is too common. Choose a harder one."
    return None


def audit(event, user_id=None, detail=""):
    try:
        conn = db.get_db()
        conn.execute("INSERT INTO security_log (user_id, event, ip, detail) VALUES (?,?,?,?)", (user_id, event, client_ip(), detail[:200]))
        conn.commit()
    except Exception:   # noqa: BLE001 - logging must never break a request
        pass


def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]


_FORM_POST = re.compile(r"(<form\b[^>]*\bmethod\s*=\s*[\"']?post[\"']?[^>]*>)", re.I)
_SCRIPT = ('<script>(function(){var T=%s;window.CSRF_TOKEN=T;var f=window.fetch;window.fetch=function(u,o){o=o||{};var m=(o.method||"GET").toUpperCase();'
           'if(m!=="GET"&&m!=="HEAD"){var h=new Headers(o.headers||{});if(!h.has("X-CSRF-Token"))h.set("X-CSRF-Token",T);o.headers=h;}return f.call(this,u,o);};'
           'document.addEventListener("DOMContentLoaded",function(){document.querySelectorAll("form").forEach(function(fm){'
           'if((fm.method||"").toLowerCase()==="post"&&!fm.querySelector("input[name=csrf_token]")){var i=document.createElement("input");'
           'i.type="hidden";i.name="csrf_token";i.value=T;fm.appendChild(i);}});});})();</script>')


def init_app(app):
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", PERMANENT_SESSION_LIFETIME=timedelta(days=7))
    app.config.setdefault("MAX_CONTENT_LENGTH", 32 * 1024 * 1024)
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.route("/favicon.ico")
    def _favicon():
        return ("", 204)   # no cookie, no error page: keeps the first visit's session cookie intact

    @app.before_request
    def _csrf_check():
        if session.get("user_id"):
            session.permanent = True
        if request.method in ("GET", "HEAD", "OPTIONS") or app.config.get("TESTING") and not app.config.get("CSRF_IN_TESTS"):
            return None
        if request.path.startswith(EXEMPT_PATHS):
            return None
        sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token") or ""
        if not sent or not hmac.compare_digest(sent, session.get("_csrf", "")):
            audit("csrf_blocked", session.get("user_id"), request.path)
            if request.path.startswith("/api/") or request.is_json:
                return jsonify(error="Your session expired. Please refresh the page and try again."), 400
            abort(400, "Your session expired. Please go back, refresh the page and try again.")
        return None

    @app.after_request
    def _headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "geolocation=(self), camera=(), microphone=()")
        if request.is_secure or app.config.get("SESSION_COOKIE_SECURE"):
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        if resp.mimetype == "text/html":
            resp.headers["Cache-Control"] = "no-store" if session.get("user_id") else resp.headers.get("Cache-Control", "no-cache")
            if not resp.direct_passthrough:
                try:
                    body = resp.get_data(as_text=True)
                    # Only pages that really carry a form (or are normal pages) get a token. An error page such as a
                    # 404 must NOT start a new session: a browser asks for /favicon.ico at the same time as the
                    # page, and a second cookie would overwrite the first, so the form's token no longer matched.
                    if resp.status_code == 204 or not body.strip():
                        return resp
                    if resp.status_code >= 400 and "<form" not in body.lower():
                        return resp
                    tok = csrf_token()
                    body = _FORM_POST.sub(lambda m: m.group(1) + f'<input type="hidden" name="csrf_token" value="{tok}">', body)
                    if "</body>" in body:
                        body = body.replace("</body>", _SCRIPT % repr(tok).replace("'", '"') + "</body>", 1)
                    resp.set_data(body)
                except (RuntimeError, UnicodeDecodeError):
                    pass
        return resp
