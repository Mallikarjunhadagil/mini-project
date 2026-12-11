"""Production records (crops + milk), animals, reminders, cattle trades, dairy payments, fodder planner. Farmer accounts only."""
from datetime import date, datetime, timedelta

from flask import flash, redirect, render_template, request, url_for

import db
from farmconnect.utils import current_user, login_required, notify
from farmtools import UNIT_KG, _d, _num, _period, ft, send_outbound
from services import dairy as ds
from services import yield_est

SALE_UNITS = UNIT_KG


def _today():
    return date.today().isoformat()


def _own_animal(conn, aid, uid):
    return conn.execute("SELECT * FROM animals WHERE id=? AND user_id=?", (aid, uid)).fetchone()


# ------------------------------------------------------------------ reminders
def due_reminders(conn, uid, days=14):
    """Vaccinations / calvings / other follow-ups that are overdue or due within `days` days."""
    until = (date.today() + timedelta(days=days)).isoformat()
    rows = conn.execute(
        """SELECT e.*, a.tag, a.kind AS animal_kind FROM animal_events e JOIN animals a ON a.id=e.animal_id
           WHERE e.user_id=? AND a.status='active' AND e.next_due IS NOT NULL AND e.next_due <= ?
             AND NOT EXISTS (SELECT 1 FROM animal_events e2 WHERE e2.animal_id=e.animal_id AND e2.kind=e.kind AND e2.id>e.id)
           ORDER BY e.next_due""", (uid, until)).fetchall()
    out = []
    for r in rows:
        late = (date.today() - date.fromisoformat(r["next_due"])).days
        label = "Expected calving" if r["kind"].startswith("Insemination") else r["kind"] + " due"
        out.append({"animal_id": r["animal_id"], "tag": r["tag"], "label": label, "due": r["next_due"], "late": late, "event_id": r["id"]})
    return out


def remind_due(conn):
    """Scheduled job: tell each farmer once a day about follow-ups due within 3 days (in-app + verified email/SMS)."""
    sent = 0
    for uid in [r[0] for r in conn.execute("SELECT DISTINCT user_id FROM animal_events WHERE next_due IS NOT NULL")]:
        items = [i for i in due_reminders(conn, uid, 3)
                 if (conn.execute("SELECT reminded_on FROM animal_events WHERE id=?", (i["event_id"],)).fetchone()[0] or "") != _today()]
        for i in items:
            conn.execute("UPDATE animal_events SET reminded_on=? WHERE id=?", (_today(), i["event_id"]))
        if items:
            text = "Dairy reminder: " + "; ".join(f"{i['label']} for {i['tag']} on {i['due']}" for i in items[:5])
            notify(conn, uid, text, "/farm/dairy/animals")
            send_outbound(conn, uid, text)
            sent += 1
        conn.commit()
    return sent


# ------------------------------------------------------------------ production record
@ft.route("/production")
@login_required
def production_page():
    me, conn = current_user(), db.get_db()
    uid = me["id"]
    key, start, end = _period(request.args.get("period"))
    crops = {}
    for r in conn.execute("SELECT * FROM harvests WHERE user_id=? ORDER BY harvest_date DESC, id DESC", (uid,)).fetchall():
        c = crops.setdefault(r["crop"].lower(), {"crop": r["crop"], "period_kg": 0, "all_kg": 0, "home_all": 0, "area": 0, "area_kg": 0, "n": 0})
        c["all_kg"] += r["quantity_kg"]
        c["home_all"] += r["home_use_kg"]
        if start <= r["harvest_date"] <= end:
            c["period_kg"] += r["quantity_kg"]
            c["n"] += 1
            if r["area_acre"]:
                c["area"] += r["area_acre"]
                c["area_kg"] += r["quantity_kg"]
    sold = {}
    for r in conn.execute("SELECT LOWER(TRIM(crop)) AS k, quantity, unit FROM farm_sales WHERE user_id=?", (uid,)):
        sold[r["k"]] = sold.get(r["k"], 0) + r["quantity"] * SALE_UNITS.get(r["unit"], 1)
    for r in conn.execute("SELECT LOWER(TRIM(product_name)) AS k, SUM(COALESCE(delivered_qty, quantity)) AS kg FROM fc_orders "
                          "WHERE farmer_id=? AND status='completed' GROUP BY LOWER(TRIM(product_name))", (uid,)):
        sold[r["k"]] = sold.get(r["k"], 0) + (r["kg"] or 0)
    rows = []
    for k, c in crops.items():
        typical = None
        for mk, base in yield_est.BASE.items():
            if mk == k and base[3] == "kg":
                typical = round(base[1] * 0.404686)       # typical kg per acre
        per_acre = round(c["area_kg"] / c["area"]) if c["area"] else None
        rows.append(dict(c, sold=sold.get(k, 0), in_hand=c["all_kg"] - c["home_all"] - sold.get(k, 0), per_acre=per_acre, typical=typical))
    rows.sort(key=lambda r: -r["period_kg"])
    milk = conn.execute("SELECT COALESCE(SUM(litres),0) AS l, COALESCE(SUM(amount),0) AS amt, COUNT(DISTINCT milk_date) AS days FROM milk_log "
                        "WHERE user_id=? AND milk_date BETWEEN ? AND ?", (uid, start, end)).fetchone()
    by_month = conn.execute("SELECT substr(milk_date,1,7) AS m, SUM(litres) AS l FROM milk_log WHERE user_id=? AND milk_date BETWEEN ? AND ? "
                            "GROUP BY m ORDER BY m DESC LIMIT 12", (uid, start, end)).fetchall()
    per_animal = conn.execute("SELECT a.tag, SUM(m.litres) AS l, COUNT(DISTINCT m.milk_date) AS days FROM milk_log m JOIN animals a ON a.id=m.animal_id "
                              "WHERE m.user_id=? AND m.milk_date BETWEEN ? AND ? GROUP BY a.id ORDER BY l DESC", (uid, start, end)).fetchall()
    harvests = conn.execute("SELECT * FROM harvests WHERE user_id=? AND harvest_date BETWEEN ? AND ? ORDER BY harvest_date DESC, id DESC LIMIT 40",
                            (uid, start, end)).fetchall()
    return render_template("ft_production.html", active="production", rows=rows, milk=milk, by_month=by_month, per_animal=per_animal,
                           harvests=harvests, periods=__import__("farmtools").PERIODS, period=key, today=_today())


@ft.route("/production/harvest", methods=["POST"])
@login_required
def harvest_add():
    f = request.form
    crop = " ".join(f.get("crop", "").split())[:60]
    qty, unit = _num(f.get("quantity")), f.get("unit", "kg")
    area, home = _num(f.get("area")), _num(f.get("home_use")) or 0
    day = _d(f.get("harvest_date"))
    if not crop or unit not in SALE_UNITS or not qty or not 0 < qty <= 1e8 or not day or day > _today() or (area is not None and not 0 < area <= 100000):
        flash("Enter the crop, the quantity harvested and a valid date.", "danger")
    elif home < 0 or home * SALE_UNITS[unit] > qty * SALE_UNITS[unit]:
        flash("The quantity kept at home cannot be more than the harvest.", "danger")
    else:
        conn = db.get_db()
        conn.execute("INSERT INTO harvests (user_id, crop, harvest_date, area_acre, quantity_kg, home_use_kg, note) VALUES (?,?,?,?,?,?,?)",
                     (current_user()["id"], crop.lower(), day, area, qty * SALE_UNITS[unit], home * SALE_UNITS[unit], " ".join(f.get("note", "").split())[:200]))
        conn.commit()
        flash("Harvest recorded.", "success")
    return redirect(url_for("ft.production_page"))


@ft.route("/production/harvest/<int:hid>/delete", methods=["POST"])
@login_required
def harvest_delete(hid):
    conn = db.get_db()
    conn.execute("DELETE FROM harvests WHERE id=? AND user_id=?", (hid, current_user()["id"]))
    conn.commit()
    flash("Harvest deleted.", "success")
    return redirect(url_for("ft.production_page"))


# ------------------------------------------------------------------ animals
@ft.route("/dairy/animals")
@login_required
def animals_page():
    conn, uid = db.get_db(), current_user()["id"]
    since = (date.today() - timedelta(days=29)).isoformat()
    animals = conn.execute(
        """SELECT a.*, (SELECT COALESCE(SUM(litres),0) FROM milk_log m WHERE m.animal_id=a.id AND m.milk_date >= ?) AS litres30,
                  (SELECT MAX(event_date) FROM animal_events e WHERE e.animal_id=a.id AND e.kind='Calving') AS last_calving
           FROM animals a WHERE a.user_id=? ORDER BY (a.status='active') DESC, a.tag""", (since, uid)).fetchall()
    return render_template("ft_animals.html", active="dairy", animals=animals, reminders=due_reminders(conn, uid, 30), kinds=ds.ANIMAL_KINDS, today=_today())


@ft.route("/dairy/animals/add", methods=["POST"])
@login_required
def animal_add():
    f, conn, uid = request.form, db.get_db(), current_user()["id"]
    tag = " ".join(f.get("tag", "").split())[:30]
    kind, source = f.get("kind", ""), f.get("source", "born")
    dob, price = _d(f.get("dob")), _num(f.get("price"))
    if not tag or kind not in ds.ANIMAL_KINDS or source not in ("born", "bought") or (f.get("dob") and (not dob or dob > _today())):
        flash("Enter a name or tag, choose the type, and a valid birth date.", "danger")
    elif conn.execute("SELECT 1 FROM animals WHERE user_id=? AND LOWER(tag)=LOWER(?) AND status='active'", (uid, tag)).fetchone():
        flash("You already have an active animal with that tag.", "warning")
    else:
        cur = conn.execute("INSERT INTO animals (user_id, tag, kind, breed, dob, source, note) VALUES (?,?,?,?,?,?,?)",
                           (uid, tag, kind, " ".join(f.get("breed", "").split())[:40], dob, source, " ".join(f.get("note", "").split())[:200]))
        if source == "bought" and price and 0 < price <= 1e7:
            conn.execute("INSERT INTO cattle_trades (user_id, animal_id, trade_date, kind, amount, party) VALUES (?,?,?,?,?,?)",
                         (uid, cur.lastrowid, _d(f.get("trade_date"), _today()), "buy", price, " ".join(f.get("party", "").split())[:60]))
        conn.commit()
        flash("Animal added.", "success")
    return redirect(url_for("ft.animals_page"))


@ft.route("/dairy/animals/<int:aid>")
@login_required
def animal_detail(aid):
    conn, uid = db.get_db(), current_user()["id"]
    a = _own_animal(conn, aid, uid)
    if not a:
        flash("Animal not found.", "warning")
        return redirect(url_for("ft.animals_page"))
    events = conn.execute("SELECT * FROM animal_events WHERE animal_id=? AND user_id=? ORDER BY event_date DESC, id DESC", (aid, uid)).fetchall()
    since = (date.today() - timedelta(days=29)).isoformat()
    m = conn.execute("SELECT COALESCE(SUM(litres),0) AS l, COUNT(DISTINCT milk_date) AS d, SUM(litres*fat)/NULLIF(SUM(CASE WHEN fat IS NOT NULL THEN litres END),0) AS fat "
                     "FROM milk_log WHERE animal_id=? AND user_id=? AND milk_date >= ?", (aid, uid, since)).fetchone()
    trades = conn.execute("SELECT * FROM cattle_trades WHERE animal_id=? AND user_id=? ORDER BY trade_date", (aid, uid)).fetchall()
    last_calving = next((e["event_date"] for e in events if e["kind"] == "Calving"), None)
    dim = (date.today() - date.fromisoformat(last_calving)).days if last_calving else None
    return render_template("ft_animal.html", active="dairy", a=a, events=events, m=m, trades=trades, event_kinds=ds.EVENT_KINDS, today=_today(), dim=dim)


@ft.route("/dairy/animals/<int:aid>/event", methods=["POST"])
@login_required
def animal_event(aid):
    f, conn, uid = request.form, db.get_db(), current_user()["id"]
    a = _own_animal(conn, aid, uid)
    kind, day = f.get("kind", ""), _d(f.get("event_date"))
    if not a or kind not in ds.EVENT_KINDS or not day or day > _today():
        flash("Choose the event type and a valid date (not in the future).", "danger")
        return redirect(url_for("ft.animals_page"))
    due = _d(f.get("next_due"))
    repeat = _num(f.get("repeat_days"))
    if not due and repeat and 1 <= repeat <= 3650:
        due = (date.fromisoformat(day) + timedelta(days=int(repeat))).isoformat()
    if kind.startswith("Insemination") and not due:
        due = ds.expected_calving(day, a["kind"])                      # expected calving date
    conn.execute("INSERT INTO animal_events (user_id, animal_id, kind, event_date, next_due, note) VALUES (?,?,?,?,?,?)",
                 (uid, aid, kind, day, due, " ".join(f.get("note", "").split())[:200]))
    conn.commit()
    flash("Saved." + (f" Next date: {due}." if due else ""), "success")
    return redirect(url_for("ft.animal_detail", aid=aid))


@ft.route("/dairy/event/<int:eid>/delete", methods=["POST"])
@login_required
def event_delete(eid):
    conn, uid = db.get_db(), current_user()["id"]
    r = conn.execute("SELECT animal_id FROM animal_events WHERE id=? AND user_id=?", (eid, uid)).fetchone()
    conn.execute("DELETE FROM animal_events WHERE id=? AND user_id=?", (eid, uid))
    conn.commit()
    return redirect(url_for("ft.animal_detail", aid=r["animal_id"]) if r else url_for("ft.animals_page"))


@ft.route("/dairy/animals/<int:aid>/close", methods=["POST"])
@login_required
def animal_close(aid):
    f, conn, uid = request.form, db.get_db(), current_user()["id"]
    a = _own_animal(conn, aid, uid)
    outcome = f.get("outcome")
    if not a or a["status"] != "active" or outcome not in ("sold", "died"):
        flash("Nothing changed.", "warning")
        return redirect(url_for("ft.animals_page"))
    price = _num(f.get("price"))
    if outcome == "sold":
        if not price or not 0 < price <= 1e7:
            flash("Enter the price you sold it for.", "danger")
            return redirect(url_for("ft.animal_detail", aid=aid))
        conn.execute("INSERT INTO cattle_trades (user_id, animal_id, trade_date, kind, amount, party) VALUES (?,?,?,?,?,?)",
                     (uid, aid, _d(f.get("trade_date"), _today()), "sell", price, " ".join(f.get("party", "").split())[:60]))
    conn.execute("UPDATE animals SET status=? WHERE id=?", (outcome, aid))
    conn.commit()
    flash("Marked as " + outcome + ("; the sale is added to your dairy profit." if outcome == "sold" else "."), "success")
    return redirect(url_for("ft.animals_page"))


# ------------------------------------------------------------------ dairy payments
@ft.route("/dairy/payments", methods=["GET", "POST"])
@login_required
def payments_page():
    conn, uid = db.get_db(), current_user()["id"]
    if request.method == "POST":
        amount, day = _num(request.form.get("amount")), _d(request.form.get("pay_date"))
        if not amount or not 0 < amount <= 1e8 or not day or day > _today():
            flash("Enter the amount received and a valid date.", "danger")
        else:
            conn.execute("INSERT INTO dairy_payments (user_id, pay_date, amount, period_note) VALUES (?,?,?,?)",
                         (uid, day, amount, " ".join(request.form.get("period_note", "").split())[:80]))
            conn.commit()
            flash("Payment recorded.", "success")
        return redirect(url_for("ft.payments_page"))
    earned = conn.execute("SELECT COALESCE(SUM(amount),0) FROM milk_log WHERE user_id=?", (uid,)).fetchone()[0]
    received = conn.execute("SELECT COALESCE(SUM(amount),0) FROM dairy_payments WHERE user_id=?", (uid,)).fetchone()[0]
    pays = conn.execute("SELECT * FROM dairy_payments WHERE user_id=? ORDER BY pay_date DESC, id DESC LIMIT 40", (uid,)).fetchall()
    return render_template("ft_payments.html", active="dairy", earned=earned, received=received, balance=earned - received, pays=pays, today=_today())


@ft.route("/dairy/payments/<int:pid>/delete", methods=["POST"])
@login_required
def payment_delete(pid):
    conn = db.get_db()
    conn.execute("DELETE FROM dairy_payments WHERE id=? AND user_id=?", (pid, current_user()["id"]))
    conn.commit()
    return redirect(url_for("ft.payments_page"))


# ------------------------------------------------------------------ fodder planner
@ft.route("/dairy/fodder", methods=["GET", "POST"])
@login_required
def fodder_page():
    f, plan, error = (request.form if request.method == "POST" else {}), None, None
    if request.method == "POST":
        try:
            plan = ds.fodder_plan(int(_num(f.get("animals")) or 0), _num(f.get("weight")) or 0, _num(f.get("milk")) or 0,
                                  _num(f.get("green")) or 0, _num(f.get("dry")) or 0, _num(f.get("conc")) or 0)
        except ValueError as exc:
            error = str(exc)
    else:
        conn, uid = db.get_db(), current_user()["id"]
        n = conn.execute("SELECT COUNT(*) FROM animals WHERE user_id=? AND status='active'", (uid,)).fetchone()[0]
        f = {"animals": n or "", "weight": 400}
    return render_template("ft_fodder.html", active="dairy", form=f, plan=plan, error=error)


@ft.route("/dairy/reminders")
@login_required
def reminders_json():
    from flask import jsonify
    return jsonify(reminders=due_reminders(db.get_db(), current_user()["id"], 30))
