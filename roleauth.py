"""Role-based welcome page, Farmer / Business Buyer login + registration, and role guards.

Reuses the existing users table (users.role is 'farmer' or 'buyer'), the same session key (session['user_id'])
and the same password hashing as the original /login and /register routes - there is no second auth system.
"""
from flask import flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db
import security
from farmconnect import photos
from farmconnect.constants import PLACES
from farmconnect.utils import EMAIL_RE, clean, normalize_phone

BUYER_TYPES = ["Supermarket", "Restaurant", "Grocery Store", "Wholesaler", "Other"]
ROLE_LABEL = {"farmer": "Farmer", "buyer": "Business Buyer"}

# Pages / APIs that only make sense for farmers. Business buyers are sent to their own dashboard.
FARMER_ONLY = {"home", "expenses_page", "disease_page", "crop_page",
               "api_expenses", "api_expense_item", "api_expense_summary", "api_disease", "api_crop", "api_crop_location", "api_location_resolve", "api_location_water"}


def home_for(role):
    return url_for("fc.dashboard_buyer") if role == "buyer" else url_for("home")


def safe_next(role):
    nxt = request.args.get("next") or request.form.get("next") or ""
    if nxt.startswith("/") and not nxt.startswith("//") and "\\" not in nxt:
        if role == "buyer" and not nxt.startswith("/farmconnect"):
            return ""
        return nxt
    return ""


def _home_photo(basename, *slots):
    """Homepage photo: a file you drop into static/img/ (home_farmer.jpg / home_supermarket.jpg) wins,
    then the Farm Connect photo manifest; None -> the page draws its built-in illustration."""
    import os
    from flask import current_app
    for ext in ("jpg", "jpeg", "png", "webp"):
        if os.path.exists(os.path.join(current_app.static_folder, "img", f"{basename}.{ext}")):
            alt = "Indian farmer in a green field" if "farmer" in basename else "Modern supermarket with fresh produce"
            return {"url": url_for("static", filename=f"img/{basename}.{ext}"), "alt": alt}
    for slot in slots:
        ph = photos.photo(slot)
        if ph:
            return ph
    return None


def init_app(app):
    @app.before_request
    def role_guard():
        uid = session.get("user_id")
        if not uid or not (request.endpoint in FARMER_ONLY or (request.endpoint or "").startswith("ft.")):
            return None
        row = db.get_db().execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()
        if row and row["role"] == "buyer":
            if request.path.startswith("/api/"):
                return jsonify(error="This feature is only available to farmer accounts."), 403
            flash("That page is for farmers. Here is your Business Buyer dashboard.", "info")
            return redirect(url_for("fc.dashboard_buyer"))
        return None

    @app.route("/")
    def welcome():
        return render_template("welcome.html", farmer_photo=_home_photo("home_farmer", "farmer_card", "hero"),
                               buyer_photo=_home_photo("home_supermarket", "supermarket_card"))

    def auth_page(role, tab="login", form=None):
        user_row = None
        if session.get("user_id"):
            user_row = db.get_db().execute("SELECT role FROM users WHERE id=?", (session["user_id"],)).fetchone()
        return render_template("auth_role.html", role=role, label=ROLE_LABEL[role], tab=tab, form=form or {},
                               places=sorted(PLACES), business_types=BUYER_TYPES,
                               next_url=request.args.get("next", ""), logged_role=user_row["role"] if user_row else None)

    def make_role_routes(role):
        def page():
            return auth_page(role, "register" if request.args.get("tab") == "register" else "login")

        def login():
            email = clean(request.form.get("email"), 120).lower()
            password = request.form.get("password", "")
            lock_key = "login:" + email
            if security.too_many("loginip:" + security.client_ip(), 30, 600, count=False) or security.too_many(lock_key, 8, 900, count=False):
                flash("Too many attempts. Please wait 15 minutes and try again, or reset your password.", "danger")
                return auth_page(role, "login", {"email": email}), 429
            row = db.get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if not row:
                security.dummy_check(password)
            if not row or not check_password_hash(row["password_hash"], password):
                security.too_many(lock_key, 8, 900)
                security.too_many("loginip:" + security.client_ip(), 30, 600)
                security.audit("login_failed", row["id"] if row else None, role)
                flash("Incorrect email or password.", "danger")
                return auth_page(role, "login", {"email": email}), 401
            if (row["role"] or "farmer") != role:
                other = "Business Buyer" if role == "farmer" else "Farmer"
                flash(f"This account is registered as a {other}. Please use the {other} login on the home page.", "warning")
                return auth_page(role, "login", {"email": email}), 403
            security.reset(lock_key)
            security.audit("login_ok", row["id"], role)
            session.clear()
            session["user_id"] = row["id"]
            session["role"] = role
            return redirect(safe_next(role) or home_for(role))

        def register():
            f = request.form
            name = clean(f.get("name"), 80)
            email = clean(f.get("email"), 120).lower()
            phone_raw = clean(f.get("phone"), 20)
            phone = normalize_phone(phone_raw) if phone_raw else ""
            pw, pw2 = f.get("password", ""), f.get("confirm_password", "")
            problems = []
            if not name:
                problems.append("Please enter your name.")
            if not EMAIL_RE.match(email):
                problems.append("Please enter a valid email address.")
            if not phone:
                problems.append("Enter a valid 10-digit Indian mobile number.")
            if security.password_problem(pw):
                problems.append(security.password_problem(pw))
            elif pw != pw2:
                problems.append("The two passwords do not match.")
            business_name = btype = location = ""
            if role == "buyer":
                business_name = clean(f.get("business_name"), 100)
                btype = f.get("business_type", "")
                location = f.get("business_location", "")
                if not business_name:
                    problems.append("Please enter your business name.")
                if btype not in BUYER_TYPES:
                    problems.append("Please choose a business type.")
                if location not in PLACES:
                    problems.append("Please choose your business location.")
            conn = db.get_db()
            if not problems and conn.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                problems.append("An account with this email already exists. Please log in instead.")
            if problems:
                for p in problems:
                    flash(p, "danger")
                keep = {k: f.get(k, "") for k in ("name", "email", "phone", "business_name", "business_type", "business_location")}
                return auth_page(role, "register", keep), 400
            cur = conn.execute(
                """INSERT INTO users (name, email, password_hash, role, phone, district, business_name, business_type)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (name, email, generate_password_hash(pw), role, phone, location, business_name, btype))
            conn.commit()
            security.audit("register", cur.lastrowid, role)
            session.clear()
            session["user_id"] = cur.lastrowid
            session["role"] = role
            flash("Your account is ready. Welcome!", "success")
            return redirect(home_for(role))

        app.add_url_rule(f"/{role}", f"{role}_auth", page)
        app.add_url_rule(f"/{role}/login", f"{role}_login", login, methods=["POST"])
        app.add_url_rule(f"/{role}/register", f"{role}_register", register, methods=["POST"])

    make_role_routes("farmer")
    make_role_routes("buyer")
