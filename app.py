"""Smart Farming Assistant - Flask application."""
import os
import re
from datetime import date, datetime
from functools import wraps

from flask import (Flask, flash, jsonify, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import config
import db
import farmconnect
from services import location_crop
from services import crop, disease, market, weather

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY

# ---- production (Render, Cloud Run, ...): trust the proxy's HTTPS headers and harden the session cookie
if os.getenv("RENDER") or os.getenv("PRODUCTION") == "1":
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      PREFERRED_URL_SCHEME="https")
# room for a product form with several photos; each route enforces its own per-file limit
app.config["MAX_CONTENT_LENGTH"] = (config.MAX_PRODUCT_IMAGES * config.MAX_IMAGE_MB + 3) * 1024 * 1024
db.init_app(app)
import security
security.init_app(app)
import internal
app.register_blueprint(internal.internal)
internal.start_worker(app)
import account
app.register_blueprint(account.acct)
import roleauth
roleauth.init_app(app)
import farmtools
app.register_blueprint(farmtools.ft)
socketio = farmconnect.init_app(app)   # Farm Connect marketplace (adds /farmconnect/...)

COST_FIELDS = ["seeds", "fertilizer", "pesticide", "labor", "irrigation", "equipment", "other"]
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# --------------------------------------------------------------------------- helpers
def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return db.get_db().execute("SELECT id, name, email, role FROM users WHERE id = ?", (uid,)).fetchone()


@app.context_processor
def inject_globals():
    return {"user": current_user(), "year": date.today().year}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify(error="Please log in to continue."), 401
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def err(message, status=400, **extra):
    return jsonify(error=message, **extra), status


# --------------------------------------------------------------------------- pages
@app.route("/home")
def home():
    return render_template("index.html", active="home")


@app.route("/weather")
def weather_page():
    return render_template("weather.html", active="weather")


@app.route("/expenses")
@login_required
def expenses_page():
    return render_template("expenses.html", active="expenses")


@app.route("/market")
def market_page():
    return render_template("market.html", active="market")


@app.route("/disease")
def disease_page():
    return render_template("disease.html", active="disease")


@app.route("/crop")
def crop_page():
    return render_template("crop.html", active="crop", soils=crop.SOILS, districts=sorted(location_crop.DISTRICTS))


@app.route("/about")
def about_page():
    return render_template("about.html", active="about")


# --------------------------------------------------------------------------- auth
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        problem = security.password_problem(password)
        if not name or not EMAIL_RE.match(email):
            flash("Enter your name and a valid email address.", "danger")
        elif problem:
            flash(problem, "danger")
        else:
            conn = db.get_db()
            if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                flash("An account with this email already exists. Please log in.", "warning")
            else:
                cur = conn.execute("INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                                   (name, email, generate_password_hash(password)))
                conn.commit()
                session.clear()
                session["user_id"] = cur.lastrowid
                return redirect(url_for("home"))
    return render_template("register.html", active="")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        lock_key = "login:" + email
        if security.too_many("loginip:" + security.client_ip(), 30, 600, count=False) or security.too_many(lock_key, 8, 900, count=False):
            flash("Too many attempts. Please wait 15 minutes and try again, or reset your password.", "danger")
            return render_template("login.html", active=""), 429
        row = db.get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not row:
            security.dummy_check(password)
        if row and check_password_hash(row["password_hash"], password):
            security.reset(lock_key)
            security.audit("login_ok", row["id"])
            session.clear()
            session["user_id"] = row["id"]
            nxt = request.args.get("next", "")
            if nxt.startswith("/") and not nxt.startswith("//"):
                return redirect(nxt)
            return redirect(url_for("fc.dashboard_buyer") if row["role"] == "buyer" else url_for("home"))
        security.too_many(lock_key, 8, 900)
        security.too_many("loginip:" + security.client_ip(), 30, 600)
        security.audit("login_failed", row["id"] if row else None)
        flash("Incorrect email or password.", "danger")
    return render_template("login.html", active="")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("welcome"))


@app.route("/healthz")
def healthz():
    """Used by Render's health check: confirms the app is up and the database answers."""
    try:
        db.get_db().execute("SELECT 1").fetchone()
        return jsonify(status="ok", database="ok")
    except Exception:   # noqa: BLE001
        return jsonify(status="error", database="unreachable"), 503


# --------------------------------------------------------------------------- API: status
@app.route("/api/status")
def api_status():
    return jsonify(
        weather=weather.status(),
        market=market.status(),
        disease=disease.status(),
        crop=crop.info(),
    )


# --------------------------------------------------------------------------- API: weather
@app.route("/api/weather")
def api_weather():
    q = request.args.get("q", "").strip()
    lat, lon = request.args.get("lat"), request.args.get("lon")
    try:
        if q:
            return jsonify(weather.get_weather(query=q))
        if lat is not None and lon is not None:
            lat, lon = float(lat), float(lon)
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                return err("Coordinates are out of range.")
            return jsonify(weather.get_weather(lat=lat, lon=lon))
    except ValueError:
        return err("Latitude and longitude must be numbers.")
    except weather.WeatherError as exc:
        return err(str(exc), 502)
    return err("Provide ?q=<place> or ?lat=..&lon=..")


# --------------------------------------------------------------------------- API: expenses
def _parse_expense(data):
    crop_name = str(data.get("crop", "")).strip()
    if not crop_name:
        return None, "Crop name is required."
    exp_date = str(data.get("expense_date", "")).strip()
    try:
        datetime.strptime(exp_date, "%Y-%m-%d")
    except ValueError:
        return None, "Enter a valid date."
    row = {"crop": crop_name[:60], "expense_date": exp_date, "notes": str(data.get("notes", ""))[:300]}
    for f in ["land_area"] + COST_FIELDS:
        raw = data.get(f, 0)
        raw = 0 if raw in ("", None) else raw
        try:
            val = float(raw)
        except (TypeError, ValueError):
            return None, f"{f.replace('_', ' ').title()} must be a number."
        if val < 0 or val > 1e9:
            return None, f"{f.replace('_', ' ').title()} must be zero or more."
        row[f] = val
    return row, None


def _expense_dict(r):
    d = dict(r)
    d["total"] = round(sum(d[f] for f in COST_FIELDS), 2)
    return d


@app.route("/api/expenses", methods=["GET", "POST"])
@login_required
def api_expenses():
    conn, uid = db.get_db(), session["user_id"]
    if request.method == "POST":
        row, problem = _parse_expense(request.get_json(silent=True) or {})
        if problem:
            return err(problem)
        cols = ["user_id"] + list(row)
        conn.execute(f"INSERT INTO expenses ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                     [uid] + list(row.values()))
        conn.commit()
        return jsonify(ok=True), 201
    rows = conn.execute("SELECT * FROM expenses WHERE user_id = ? ORDER BY expense_date DESC, id DESC", (uid,)).fetchall()
    return jsonify(expenses=[_expense_dict(r) for r in rows])


@app.route("/api/expenses/<int:eid>", methods=["PUT", "DELETE"])
@login_required
def api_expense_item(eid):
    conn, uid = db.get_db(), session["user_id"]
    if not conn.execute("SELECT 1 FROM expenses WHERE id = ? AND user_id = ?", (eid, uid)).fetchone():
        return err("Record not found.", 404)
    if request.method == "DELETE":
        conn.execute("DELETE FROM expenses WHERE id = ? AND user_id = ?", (eid, uid))
        conn.commit()
        return jsonify(ok=True)
    row, problem = _parse_expense(request.get_json(silent=True) or {})
    if problem:
        return err(problem)
    sets = ", ".join(f"{k} = ?" for k in row)
    conn.execute(f"UPDATE expenses SET {sets} WHERE id = ? AND user_id = ?", list(row.values()) + [eid, uid])
    conn.commit()
    return jsonify(ok=True)


@app.route("/api/expenses/summary")
@login_required
def api_expense_summary():
    uid = session["user_id"]
    rows = [_expense_dict(r) for r in db.get_db().execute(
        "SELECT * FROM expenses WHERE user_id = ?", (uid,)).fetchall()]
    today = date.today()
    try:
        year = int(request.args.get("year", today.year))
    except ValueError:
        year = today.year

    by_category = {f: round(sum(r[f] for r in rows), 2) for f in COST_FIELDS}
    by_crop, by_year = {}, {}
    by_month = [0.0] * 12
    month_total = 0.0
    for r in rows:
        y, m = int(r["expense_date"][:4]), int(r["expense_date"][5:7])
        by_crop.setdefault(r["crop"], {"total": 0.0, "area": 0.0, "records": 0})
        by_crop[r["crop"]]["total"] += r["total"]
        by_crop[r["crop"]]["area"] = max(by_crop[r["crop"]]["area"], r["land_area"])
        by_crop[r["crop"]]["records"] += 1
        by_year[y] = by_year.get(y, 0) + r["total"]
        if y == year:
            by_month[m - 1] += r["total"]
        if y == today.year and m == today.month:
            month_total += r["total"]

    return jsonify(
        total_investment=round(sum(r["total"] for r in rows), 2),
        year_total=round(by_year.get(today.year, 0), 2),
        month_total=round(month_total, 2),
        records=len(rows),
        by_category=by_category,
        by_crop={k: {**v, "total": round(v["total"], 2)} for k, v in sorted(by_crop.items())},
        by_month=[round(v, 2) for v in by_month],
        by_year={str(k): round(v, 2) for k, v in sorted(by_year.items())},
        year=year,
        years=sorted({int(r["expense_date"][:4]) for r in rows} | {today.year}, reverse=True),
    )


# --------------------------------------------------------------------------- API: market
@app.route("/api/market")
def api_market():
    result = market.get_prices(
        db.get_db(),
        q=request.args.get("q", ""),
        category=request.args.get("category", ""),
        state=request.args.get("state", ""),
        market=request.args.get("market", ""),
    )
    return jsonify(result)


# --------------------------------------------------------------------------- API: disease
@app.route("/api/disease", methods=["POST"])
def api_disease():
    file = request.files.get("image")
    if not file or not file.filename:
        return err("Please choose or capture a leaf photo first.")
    data = file.read()
    if not data:
        return err("The uploaded file is empty.")
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        return err(f"Image is too large (max {config.MAX_UPLOAD_MB} MB).", 413)
    return jsonify(disease.analyze(data))


@app.errorhandler(413)
def too_large(_e):
    return err(f"Image is too large (max {config.MAX_UPLOAD_MB} MB).", 413)


# --------------------------------------------------------------------------- API: crop
@app.route("/api/crop", methods=["POST"])
def api_crop():
    data = request.get_json(silent=True) or {}
    values, errors = crop.validate(data)
    if errors:
        return err(" ".join(errors), 400, errors=errors)
    soil = data.get("soil")
    if soil and soil not in crop.SOILS:
        return err("Unknown soil type.")
    return jsonify(crop.recommend(values, soil))


# --------------------------------------------------------------------------- API: location-based crop advice
@app.route("/api/location/resolve")
def api_location_resolve():
    q = request.args.get("q", "").strip()
    try:
        if q:
            loc = location_crop.geocode(q)
        else:
            lat, lon = float(request.args.get("lat", "")), float(request.args.get("lon", ""))
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                return err("Coordinates are out of range.")
            loc = location_crop.reverse(lat, lon)
    except ValueError:
        return err("Latitude and longitude must be numbers, or give ?q=<place>.")
    except location_crop.LocationError as exc:
        return err(str(exc), 404)
    loc["maps"] = location_crop.maps_urls(loc["lat"], loc["lon"])
    return jsonify(loc)


@app.route("/api/location/water")
def api_location_water():
    try:
        lat, lon = float(request.args.get("lat", "")), float(request.args.get("lon", ""))
        return jsonify(features=location_crop.water_features(lat, lon))
    except ValueError:
        return err("Latitude and longitude must be numbers.")
    except location_crop.LocationError as exc:
        return err(str(exc), 502)


@app.route("/api/crop/location", methods=["POST"])
def api_crop_location():
    data = request.get_json(silent=True) or {}
    district = data.get("district") or ""
    if district and district not in location_crop.DISTRICTS:
        district = location_crop.match_district(district) or ""
    soil = data.get("soil") or None
    if soil and soil not in crop.SOILS:
        return err("Unknown soil type.")
    water = data.get("water") or {}
    has_water = any(bool(water.get(k)) for k in ("well", "borewell", "surface"))
    if not district and not data.get("state_other"):
        return err("Choose your district, or use your location, first.")
    return jsonify(location_crop.recommend(district, soil, has_water, state=data.get("state")))


if __name__ == "__main__":
    # The Flask debugger can run code on your computer, so it is OFF unless you set FLASK_DEBUG=1 yourself - never on a public link.
    debug = os.getenv("FLASK_DEBUG") == "1"
    if socketio:    # Flask-SocketIO is installed: live chat push
        socketio.run(app, debug=debug, host="0.0.0.0", port=5000, allow_unsafe_werkzeug=True)
    else:
        app.run(debug=debug, host="0.0.0.0", port=5000)
