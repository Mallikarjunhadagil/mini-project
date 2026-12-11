"""Landing page, joining as a farmer / business buyer, photo credits, uploaded-media route."""
import os

from flask import abort, flash, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import generate_password_hash

import config
import db
from . import photos
from .bp import bp
from .constants import BUSINESS_TYPES, PLACES
from .utils import EMAIL_RE, clean, current_user, normalize_phone


def landing_stats(conn):
    one = lambda sql: conn.execute(sql).fetchone()[0]
    return {
        "farmers": one("SELECT COUNT(*) FROM users WHERE role='farmer' AND id IN (SELECT farmer_id FROM fc_products)"),
        "products": one("SELECT COUNT(*) FROM fc_products WHERE status='active'"),
        "buyers": one("SELECT COUNT(*) FROM users WHERE role='buyer'"),
        "orders": one("SELECT COUNT(*) FROM fc_orders WHERE status='completed'"),
        "demo": one("SELECT (SELECT COUNT(*) FROM users WHERE is_demo=1) + (SELECT COUNT(*) FROM fc_products WHERE is_demo=1)"),
    }


@bp.route("/")
def landing():
    conn = db.get_db()
    featured = conn.execute(
        """SELECT p.*, u.name AS farmer_name, u.verified AS farmer_verified,
                  (SELECT filename FROM fc_product_images WHERE product_id = p.id ORDER BY position, id LIMIT 1) AS image
           FROM fc_products p JOIN users u ON u.id = p.farmer_id
           WHERE p.status='active' ORDER BY p.id DESC LIMIT 6""").fetchall()
    return render_template("farmconnect/landing.html", fc_active="home", stats=landing_stats(conn), featured=featured)


@bp.route("/join/<role>", methods=["GET", "POST"])
def join(role):
    if role not in ("farmer", "buyer"):
        abort(404)
    me = current_user()
    if me:
        flash("You are already signed in.", "info")
        return redirect(url_for("fc.dashboard"))
    form = request.form if request.method == "POST" else {}
    if request.method == "POST":
        name = clean(form.get("name"), 80)
        email = clean(form.get("email"), 120).lower()
        password = form.get("password", "")
        phone_raw = clean(form.get("phone"), 20)
        phone = normalize_phone(phone_raw) if phone_raw else ""
        district = form.get("district", "")
        business_name = clean(form.get("business_name"), 100)
        business_type = form.get("business_type", "")
        problems = []
        if not name:
            problems.append("Please enter your name.")
        if not EMAIL_RE.match(email):
            problems.append("Please enter a valid email address.")
        if len(password) < 6:
            problems.append("The password needs at least 6 characters.")
        if phone_raw and not phone:
            problems.append("Enter a 10-digit Indian mobile number (or leave it blank).")
        if district not in PLACES:
            problems.append("Please choose your district or city.")
        if role == "buyer":
            if not business_name:
                problems.append("Please enter your business name.")
            if business_type not in BUSINESS_TYPES:
                problems.append("Please choose your business type.")
        conn = db.get_db()
        if not problems and conn.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            problems.append("An account with this email already exists. Please log in.")
        if problems:
            for p in problems:
                flash(p, "danger")
        else:
            cur = conn.execute(
                """INSERT INTO users (name, email, password_hash, role, phone, share_phone, district, village,
                                      business_name, business_type)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (name, email, generate_password_hash(password), role, phone,
                 1 if (phone and form.get("share_phone")) else 0, district, clean(form.get("village"), 80),
                 business_name, business_type if role == "buyer" else ""))
            conn.commit()
            session.clear()
            session["user_id"] = cur.lastrowid
            flash("Welcome to Farm Connect! Your account is ready.", "success")
            return redirect(url_for("fc.dashboard"))
    return render_template("farmconnect/join.html", fc_active="", role=role, form=form,
                           places=sorted(PLACES), business_types=BUSINESS_TYPES)


@bp.route("/photo-credits")
def photo_credits():
    return render_template("farmconnect/credits.html", fc_active="", credits=photos.credits(), slots=photos.SLOTS)


@bp.route("/media/<kind>/<filename>")
def media(kind, filename):
    if kind not in ("products", "profiles") or os.path.basename(filename) != filename:
        abort(404)
    folder = os.path.join(config.UPLOAD_DIR, kind)
    if not os.path.exists(os.path.join(folder, filename)):
        abort(404)
    resp = send_from_directory(folder, filename, max_age=86400)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp
