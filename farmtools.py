"""Farmer tools: yield & revenue estimator, crop calendar, profit report, price alerts. Farmer accounts only."""
from datetime import date, datetime, timedelta

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

import db
from farmconnect.utils import current_user, login_required, notify
from services import crop as crop_service
from services import dairy as dairy_service
from services import dairy as ds_service
from services import messaging
from services import crop_calendar, market, yield_est

ft = Blueprint("ft", __name__, url_prefix="/farm")


def _num(v):
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ yield estimator
@ft.route("/yield", methods=["GET", "POST"])
@login_required
def yield_page():
    form, result, error, price_note = request.form if request.method == "POST" else {}, None, None, None
    if request.method == "POST":
        f = request.form
        conditions = None
        raw = {k: f.get(k, "").strip() for k in crop_service.FEATURES}
        if any(raw.values()):
            conditions, errs = crop_service.validate(raw)
            if errs:
                error, conditions = "Soil / weather readings: " + " ".join(errs) + " (or leave them all empty).", None
        if not error:
            area = _num(f.get("area"))
            price = _num(f.get("price"))
            crop = f.get("crop", "")
            try:
                if price is None or price <= 0:
                    p, mode, price_note = yield_est.market_price(db.get_db(), crop)
                    if p:
                        price = p
                        price_note = ("SAMPLE " if mode == "demo" else "") + price_note + " - you can type your own price instead."
                result = yield_est.estimate(crop, area, f.get("unit", "acre"), f.get("soil") or None,
                                            f.get("irrigation", ""), f.get("fertiliser", ""), conditions, price)
            except ValueError as exc:
                error = str(exc)
    return render_template("ft_yield.html", active="yield", form=form, result=result, error=error, price_note=price_note,
                           crops=yield_est.crops(), soils=crop_service.SOILS, irrigation=yield_est.IRRIGATION,
                           fertiliser=yield_est.FERTILISER, labels=crop_service.LABELS, units=crop_service.UNITS,
                           features=crop_service.FEATURES)


# ------------------------------------------------------------------ crop calendar
@ft.route("/calendar", methods=["GET", "POST"])
@login_required
def calendar_page():
    cal, error = None, None
    crop = request.values.get("crop", "")
    start = request.values.get("start") or date.today().isoformat()
    if crop:
        try:
            sd = date.fromisoformat(start)
        except ValueError:
            sd = None
        if crop not in crop_calendar.CROPS or not sd:
            error = "Choose a crop and a valid sowing date."
        else:
            cal = crop_calendar.build(crop, sd)
    return render_template("ft_calendar.html", active="calendar", cal=cal, error=error, crop=crop, start=start,
                           crops=crop_calendar.crops(), today=date.today())


# ------------------------------------------------------------------ money: period helper, profit, local sales, dairy
PERIODS = {"all": "All time", "30d": "Last 30 days", "month": "This month", "year": "This year"}
UNIT_KG = {"kg": 1, "quintal": 100, "tonne": 1000}


def _period(key):
    today = date.today()
    key = key if key in PERIODS else "all"
    start = {"all": "0000-01-01", "30d": (today - timedelta(days=30)).isoformat(), "month": today.replace(day=1).isoformat(),
             "year": today.replace(month=1, day=1).isoformat()}[key]
    return key, start, "9999-12-31"


def _d(v, default=None):
    try:
        return date.fromisoformat(v).isoformat()
    except (TypeError, ValueError):
        return default


@ft.route("/profit")
@login_required
def profit_page():
    me, conn = current_user(), db.get_db()
    key, start, end = _period(request.args.get("period"))
    uid = me["id"]
    exp = conn.execute(
        """SELECT LOWER(TRIM(crop)) AS k, MIN(crop) AS crop,
                  SUM(seeds+fertilizer+pesticide+labor+irrigation+equipment+other) AS cost
           FROM expenses WHERE user_id=? AND expense_date BETWEEN ? AND ? GROUP BY LOWER(TRIM(crop))""", (uid, start, end)).fetchall()
    fc = conn.execute(
        """SELECT LOWER(TRIM(product_name)) AS k, MIN(product_name) AS name, SUM(COALESCE(delivered_qty, quantity)) AS kg,
                  SUM(COALESCE(delivered_qty, quantity) * price) AS revenue
           FROM fc_orders WHERE farmer_id=? AND status='completed' AND date(COALESCE(completed_at, updated_at)) BETWEEN ? AND ?
           GROUP BY LOWER(TRIM(product_name))""", (uid, start, end)).fetchall()
    local = conn.execute(
        """SELECT LOWER(TRIM(crop)) AS k, MIN(crop) AS name, SUM(amount) AS revenue FROM farm_sales
           WHERE user_id=? AND sale_date BETWEEN ? AND ? GROUP BY LOWER(TRIM(crop))""", (uid, start, end)).fetchall()
    table = {}

    def row(k, name):
        return table.setdefault(k, {"crop": name.title(), "cost": 0, "fc": 0, "local": 0})
    for r in exp:
        row(r["k"], r["crop"])["cost"] = r["cost"] or 0
    for r in fc:
        row(r["k"], r["name"])["fc"] = r["revenue"] or 0
    for r in local:
        row(r["k"], r["name"])["local"] = r["revenue"] or 0
    rows = list(table.values())
    for r in rows:
        r["returns"] = r["fc"] + r["local"]
        r["profit"] = r["returns"] - r["cost"]
    rows.sort(key=lambda x: -x["profit"])
    milk = conn.execute("SELECT COALESCE(SUM(litres),0) AS l, COALESCE(SUM(amount),0) AS amt FROM milk_log WHERE user_id=? AND milk_date BETWEEN ? AND ?",
                        (uid, start, end)).fetchone()
    dcost = conn.execute("SELECT COALESCE(SUM(amount),0) FROM dairy_costs WHERE user_id=? AND cost_date BETWEEN ? AND ?", (uid, start, end)).fetchone()[0]
    trades = {r["kind"]: r["t"] for r in conn.execute("SELECT kind, SUM(amount) AS t FROM cattle_trades WHERE user_id=? AND trade_date BETWEEN ? AND ? GROUP BY kind", (uid, start, end))}
    cattle_in, cattle_out = trades.get("sell", 0), trades.get("buy", 0)
    dcost += cattle_out
    dairy = {"litres": milk["l"], "income": milk["amt"] + cattle_in, "milk": milk["amt"], "cattle_sold": cattle_in, "cattle_bought": cattle_out,
             "cost": dcost, "profit": milk["amt"] + cattle_in - dcost}
    crop_t = {"cost": sum(r["cost"] for r in rows), "returns": sum(r["returns"] for r in rows)}
    crop_t["profit"] = crop_t["returns"] - crop_t["cost"]
    totals = {"cost": crop_t["cost"] + dcost, "returns": crop_t["returns"] + dairy["income"]}
    totals["profit"] = totals["returns"] - totals["cost"]
    sales = conn.execute("SELECT * FROM farm_sales WHERE user_id=? AND sale_date BETWEEN ? AND ? ORDER BY sale_date DESC, id DESC LIMIT 50",
                         (uid, start, end)).fetchall()
    return render_template("ft_profit.html", active="profit", rows=rows, totals=totals, crop_t=crop_t, dairy=dairy, sales=sales,
                           periods=PERIODS, period=key, today=date.today().isoformat())


@ft.route("/sales", methods=["POST"])
@login_required
def sale_add():
    f = request.form
    crop = " ".join(f.get("crop", "").split())[:60]
    qty, price = _num(f.get("quantity")), _num(f.get("price"))
    unit = f.get("unit", "kg")
    sale_date = _d(f.get("sale_date"))
    if not crop or unit not in UNIT_KG or not qty or not price or qty <= 0 or price <= 0 or qty > 1e7 or price > 1e7 or not sale_date \
            or sale_date > date.today().isoformat():
        flash("Enter the crop, a quantity, a price and a valid date (not in the future).", "danger")
    else:
        conn = db.get_db()
        conn.execute("INSERT INTO farm_sales (user_id, sale_date, crop, quantity, unit, price, amount, place, note) VALUES (?,?,?,?,?,?,?,?,?)",
                     (current_user()["id"], sale_date, crop.lower(), qty, unit, price, round(qty * price, 2),
                      f.get("place", "")[:40], " ".join(f.get("note", "").split())[:200]))
        conn.commit()
        flash("Sale recorded and added to your profit.", "success")
    return redirect(url_for("ft.profit_page"))


@ft.route("/sales/<int:sid>/delete", methods=["POST"])
@login_required
def sale_delete(sid):
    conn = db.get_db()
    conn.execute("DELETE FROM farm_sales WHERE id=? AND user_id=?", (sid, current_user()["id"]))
    conn.commit()
    flash("Sale deleted.", "success")
    return redirect(url_for("ft.profit_page"))


# ------------------------------------------------------------------ dairy
def _dairy_settings(conn, uid):
    r = conn.execute("SELECT * FROM dairy_settings WHERE user_id=?", (uid,)).fetchone()
    return {"rate_per_fat": r["rate_per_fat"] if r else None, "dairy_name": r["dairy_name"] if r else ""}


@ft.route("/dairy")
@login_required
def dairy_page():
    me, conn = current_user(), db.get_db()
    uid = me["id"]
    since = (date.today() - timedelta(days=29)).isoformat()
    daily = conn.execute(
        """SELECT milk_date AS d, SUM(litres) AS litres, SUM(amount) AS amount,
                  SUM(litres*fat)/NULLIF(SUM(CASE WHEN fat IS NOT NULL THEN litres END),0) AS fat
           FROM milk_log WHERE user_id=? AND milk_date >= ? GROUP BY milk_date ORDER BY milk_date DESC""", (uid, since)).fetchall()
    tot = conn.execute(
        """SELECT COALESCE(SUM(litres),0) AS litres, COALESCE(SUM(amount),0) AS amount, COUNT(DISTINCT milk_date) AS days,
                  SUM(litres*fat)/NULLIF(SUM(CASE WHEN fat IS NOT NULL THEN litres END),0) AS fat
           FROM milk_log WHERE user_id=? AND milk_date >= ?""", (uid, since)).fetchone()
    costs30 = conn.execute("SELECT COALESCE(SUM(amount),0) FROM dairy_costs WHERE user_id=? AND cost_date >= ?", (uid, since)).fetchone()[0]
    entries = conn.execute("SELECT * FROM milk_log WHERE user_id=? ORDER BY milk_date DESC, id DESC LIMIT 40", (uid,)).fetchall()
    costs = conn.execute("SELECT * FROM dairy_costs WHERE user_id=? ORDER BY cost_date DESC, id DESC LIMIT 25", (uid,)).fetchall()
    chart = [{"d": r["d"][5:], "litres": round(r["litres"], 1), "amount": round(r["amount"])} for r in reversed(daily)]
    monthly = conn.execute(
        """SELECT substr(milk_date,1,7) AS m, SUM(litres) AS litres, SUM(amount) AS amount FROM milk_log WHERE user_id=?
           GROUP BY substr(milk_date,1,7) ORDER BY m DESC LIMIT 12""", (uid,)).fetchall()
    import farmdairy
    series = [(r["d"], r["litres"]) for r in reversed(daily)]
    drop = ds_service.milk_drop(series)
    animals_active = conn.execute("SELECT id, tag FROM animals WHERE user_id=? AND status='active' ORDER BY tag", (uid,)).fetchall()
    sick = []
    for an in animals_active:
        pts = [r["l"] for r in conn.execute("SELECT SUM(litres) AS l FROM milk_log WHERE animal_id=? AND user_id=? GROUP BY milk_date ORDER BY milk_date DESC LIMIT 10", (an["id"], uid))]
        if len(pts) >= 8:
            last5, prev5 = sum(pts[:5]) / 5, sum(pts[5:10]) / len(pts[5:10])
            if prev5 > 0 and (prev5 - last5) / prev5 >= 0.25:
                sick.append({"tag": an["tag"], "drop": round((prev5 - last5) / prev5 * 100), "id": an["id"]})
    return render_template("ft_dairy.html", active="dairy", reminders=farmdairy.due_reminders(conn, uid, 14), drop=drop if drop and drop[0] >= 15 else None,
                           animal_drops=sick, animals_active=animals_active, settings=_dairy_settings(conn, uid), daily=daily, tot=tot, costs30=costs30,
                           entries=entries, costs=costs, chart=chart, monthly=monthly, categories=dairy_service.COST_CATEGORIES,
                           today=date.today().isoformat())


@ft.route("/dairy/settings", methods=["POST"])
@login_required
def dairy_settings():
    rate = _num(request.form.get("rate_per_fat"))
    if rate is not None and not 0 < rate <= 100:
        flash("Rate per fat point should be between 0 and 100.", "danger")
        return redirect(url_for("ft.dairy_page"))
    conn = db.get_db()
    conn.execute("""INSERT INTO dairy_settings (user_id, rate_per_fat, dairy_name) VALUES (?,?,?)
                    ON CONFLICT(user_id) DO UPDATE SET rate_per_fat=excluded.rate_per_fat, dairy_name=excluded.dairy_name""",
                 (current_user()["id"], rate, " ".join(request.form.get("dairy_name", "").split())[:60]))
    conn.commit()
    flash("Dairy settings saved.", "success")
    return redirect(url_for("ft.dairy_page"))


@ft.route("/dairy/milk", methods=["POST"])
@login_required
def milk_add():
    conn, uid, f = db.get_db(), current_user()["id"], request.form
    litres, fat, rate = _num(f.get("litres")), _num(f.get("fat")), _num(f.get("rate"))
    day = _d(f.get("milk_date"))
    shift = f.get("shift", "morning")
    st = _dairy_settings(conn, uid)
    animal_id = None
    if f.get("animal_id"):
        a = conn.execute("SELECT id FROM animals WHERE id=? AND user_id=? AND status='active'", (f.get("animal_id"), uid)).fetchone()
        if not a:
            flash("Choose one of your active animals, or leave it blank for the whole herd.", "danger")
            return redirect(url_for("ft.dairy_page"))
        animal_id = a["id"]
    if (rate is None or rate <= 0) and fat and st["rate_per_fat"]:
        rate = round(fat * st["rate_per_fat"], 2)                 # the dairy's own "Rs per fat point" formula
    if not litres or not 0 < litres <= 1000 or shift not in ("morning", "evening") or not day or day > date.today().isoformat() \
            or (fat is not None and not 0 < fat <= 12) or not rate or not 0 < rate <= 500:
        flash("Enter litres, a valid date, fat % (0-12, optional) and the rate per litre (or set your rate per fat point first).", "danger")
    else:
        conn.execute("INSERT INTO milk_log (user_id, milk_date, shift, litres, fat, rate, amount, dairy_name, animal_id) VALUES (?,?,?,?,?,?,?,?,?)",
                     (uid, day, shift, litres, fat, rate, round(litres * rate, 2), st["dairy_name"], animal_id))
        conn.commit()
        flash(f"Saved: {litres:g} L at Rs {rate:g} = Rs {litres * rate:,.0f}.", "success")
    return redirect(url_for("ft.dairy_page"))


@ft.route("/dairy/milk/<int:mid>/delete", methods=["POST"])
@login_required
def milk_delete(mid):
    conn = db.get_db()
    conn.execute("DELETE FROM milk_log WHERE id=? AND user_id=?", (mid, current_user()["id"]))
    conn.commit()
    flash("Entry deleted.", "success")
    return redirect(url_for("ft.dairy_page"))


@ft.route("/dairy/cost", methods=["POST"])
@login_required
def dairy_cost_add():
    f = request.form
    amount, day = _num(f.get("amount")), _d(f.get("cost_date"))
    cat = f.get("category", "")
    if cat not in dairy_service.COST_CATEGORIES or not amount or not 0 < amount <= 1e7 or not day or day > date.today().isoformat():
        flash("Choose a category, an amount and a valid date.", "danger")
    else:
        conn = db.get_db()
        conn.execute("INSERT INTO dairy_costs (user_id, cost_date, category, amount, note) VALUES (?,?,?,?,?)",
                     (current_user()["id"], day, cat, amount, " ".join(f.get("note", "").split())[:200]))
        conn.commit()
        flash("Dairy cost saved.", "success")
    return redirect(url_for("ft.dairy_page"))


@ft.route("/dairy/cost/<int:cid>/delete", methods=["POST"])
@login_required
def dairy_cost_delete(cid):
    conn = db.get_db()
    conn.execute("DELETE FROM dairy_costs WHERE id=? AND user_id=?", (cid, current_user()["id"]))
    conn.commit()
    return redirect(url_for("ft.dairy_page"))


@ft.route("/dairy/export.csv")
@login_required
def milk_export():
    import csv
    import io
    rows = db.get_db().execute("SELECT milk_date, shift, litres, fat, rate, amount, dairy_name FROM milk_log WHERE user_id=? ORDER BY milk_date, id",
                               (current_user()["id"],)).fetchall()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["date", "shift", "litres", "fat_percent", "rate_per_litre", "amount", "dairy"])
    for r in rows:
        w.writerow([r[0], r[1], r[2], "" if r[3] is None else r[3], r[4], r[5], r[6]])
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=milk_history.csv"})


@ft.route("/yield/milk", methods=["GET", "POST"])
@login_required
def milk_estimate_page():
    f, result, error = (request.form if request.method == "POST" else {}), None, None
    if request.method == "POST":
        try:
            fat = _num(f.get("fat"))
            by_fat = f.get("price_mode") == "fat"
            result = dairy_service.estimate(int(_num(f.get("animals")) or 0), _num(f.get("litres")) or 0, int(_num(f.get("days")) or 0), fat,
                                            _num(f.get("price")), by_fat, _num(f.get("feed")) or 0, _num(f.get("other")) or 0)
            result["fat"] = fat
        except ValueError as exc:
            error = str(exc)
    return render_template("ft_milk.html", active="yield", form=f, result=result, error=error, types=dairy_service.TYPES)


# ------------------------------------------------------------------ price alerts
def _price_stats(cache, crop, state):
    key = (crop.lower(), state.lower())
    if key not in cache:
        try:
            res = market.get_prices(db.get_db(), q=crop, state=state, limit=300)
            vals = [r["modal_price"] for r in res["records"] if r.get("modal_price")]
            cache[key] = {"max": max(vals), "min": min(vals), "avg": round(sum(vals) / len(vals)), "n": len(vals),
                          "mode": res["mode"], "date": res.get("latest_market_date")} if vals else None
        except Exception:   # noqa: BLE001
            cache[key] = None
    return cache[key]


def send_outbound(conn, user_id, text):
    """Email / SMS the farmer - only to contacts verified by OTP, and only if they switched it on. Returns what was sent."""
    u = conn.execute("SELECT email, phone, email_verified, phone_verified, alert_email, alert_sms FROM users WHERE id=?", (user_id,)).fetchone()
    sent = []
    if u and u["alert_email"] and u["email_verified"]:
        ok, _ = messaging.send_email(u["email"], "Farm Assistant: price alert", text)
        if ok:
            sent.append("email")
    if u and u["alert_sms"] and u["phone_verified"] and u["phone"]:
        ok, _ = messaging.send_sms(u["phone"], text)
        if ok:
            sent.append("sms")
    return sent


def run_all_alerts(conn):
    """Check every active alert of every farmer (used by the scheduled job). Returns how many farmers were checked."""
    cache = {}
    ids = [r[0] for r in conn.execute("SELECT DISTINCT user_id FROM price_alerts WHERE active=1")]
    for uid in ids:
        evaluate_alerts(conn, uid, cache)
    try:
        import farmdairy
        farmdairy.remind_due(conn)
    except Exception:   # noqa: BLE001 - a reminder problem must not stop the price alerts
        pass
    return len(ids)


def evaluate_alerts(conn, user_id, cache=None):
    """Return the user's alerts with the current market price; notify once a day when a target is reached."""
    cache = {} if cache is None else cache
    out = []
    for a in conn.execute("SELECT * FROM price_alerts WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall():
        st = _price_stats(cache, a["crop"], a["state"]) if a["active"] else None
        hit = bool(st and st["mode"] == "live" and ((a["direction"] == "above" and st["max"] >= a["target_price"])
                                                    or (a["direction"] == "below" and st["min"] <= a["target_price"])))
        if hit:
            last = a["last_triggered"]
            if not last or datetime.fromisoformat(last) < datetime.now() - timedelta(days=1):
                word = "reached" if a["direction"] == "above" else "dropped to"
                notify(conn, user_id, f"Price alert: {a['crop'].title()} has {word} your target of Rs {a['target_price']:g} per quintal "
                                      f"({'high' if a['direction'] == 'above' else 'low'}: Rs {st['max' if a['direction'] == 'above' else 'min']:g}).",
                       "/farm/alerts")          # plain path: this also runs from the scheduled job, outside a web request
                conn.execute("UPDATE price_alerts SET last_triggered=? WHERE id=?", (datetime.now().isoformat(timespec="seconds"), a["id"]))
                conn.commit()
                send_outbound(conn, user_id, f"Farm Assistant price alert: {a['crop'].title()} has {word} your target of Rs {a['target_price']:g} per quintal "
                                             f"({'highest' if a['direction'] == 'above' else 'lowest'} now Rs {st['max' if a['direction'] == 'above' else 'min']:g}).")
        out.append({"a": a, "stats": st, "hit": hit})
    return out


@ft.route("/alerts", methods=["GET", "POST"])
@login_required
def alerts_page():
    me, conn = current_user(), db.get_db()
    if request.method == "POST":
        crop = " ".join(request.form.get("crop", "").split())[:60]
        direction = request.form.get("direction", "above")
        target = _num(request.form.get("target"))
        state = request.form.get("state", "").strip()[:40]
        if not crop or direction not in ("above", "below") or not target or target <= 0:
            flash("Enter a crop name, choose above or below, and give a target price greater than zero.", "danger")
        elif conn.execute("SELECT COUNT(*) FROM price_alerts WHERE user_id=?", (me["id"],)).fetchone()[0] >= 20:
            flash("You can keep up to 20 alerts. Delete one first.", "warning")
        else:
            conn.execute("INSERT INTO price_alerts (user_id, crop, direction, target_price, state) VALUES (?,?,?,?,?)",
                         (me["id"], crop.lower(), direction, target, state))
            conn.commit()
            flash("Alert saved. You are notified when the market price reaches your target.", "success")
        return redirect(url_for("ft.alerts_page"))
    rows = evaluate_alerts(conn, me["id"])
    return render_template("ft_alerts.html", active="alerts", rows=rows, states=market.INDIAN_STATES)


@ft.route("/alerts/<int:aid>/delete", methods=["POST"])
@login_required
def alert_delete(aid):
    conn = db.get_db()
    conn.execute("DELETE FROM price_alerts WHERE id=? AND user_id=?", (aid, current_user()["id"]))
    conn.commit()
    flash("Alert deleted.", "success")
    return redirect(url_for("ft.alerts_page"))


@ft.route("/alerts/<int:aid>/toggle", methods=["POST"])
@login_required
def alert_toggle(aid):
    conn = db.get_db()
    conn.execute("UPDATE price_alerts SET active = 1 - active WHERE id=? AND user_id=?", (aid, current_user()["id"]))
    conn.commit()
    return redirect(url_for("ft.alerts_page"))


import farmdairy  # noqa: E402,F401  (adds the production / animals / payments / fodder routes to the same blueprint)
