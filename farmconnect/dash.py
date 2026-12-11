"""Dashboards (farmer / buyer), profile, buyer requirements and farmer offers."""
from datetime import date

from flask import abort, flash, redirect, render_template, request, url_for

import db
from . import matching, uploads
from .bp import bp
from .constants import BUSINESS_TYPES, CATEGORIES, ORDER_BADGES, PLACES, PRODUCT_BADGES, REQUEST_BADGES, UNITS
from .orders import create_order, stock_kg
from .utils import (category_for, clean, current_user, fmt_qty, inr, is_admin, login_required, normalize_phone, notify,
                    parse_date, role_required, system_message, to_float, to_kg)


def recent_conversations(conn, me, limit=5):
    col = "farmer_id" if me["role"] == "farmer" else "buyer_id"
    return conn.execute(
        f"""SELECT c.id, c.last_message_at, o.name AS other_name, o.business_name AS other_biz, p.name AS product_name,
                   (SELECT body FROM fc_messages WHERE conversation_id=c.id ORDER BY id DESC LIMIT 1) AS last_body,
                   (SELECT COUNT(*) FROM fc_messages WHERE conversation_id=c.id AND read_at IS NULL
                        AND (sender_id IS NULL OR sender_id != ?)) AS unread
            FROM fc_conversations c
            JOIN users o ON o.id = CASE WHEN c.farmer_id = ? THEN c.buyer_id ELSE c.farmer_id END
            LEFT JOIN fc_products p ON p.id = c.product_id
            WHERE c.{col} = ? ORDER BY c.last_message_at DESC LIMIT ?""", (me["id"], me["id"], me["id"], limit)).fetchall()


@bp.route("/dashboard")
@login_required
def dashboard():
    me = current_user()
    return redirect(url_for("fc.dashboard_farmer" if me["role"] == "farmer" else "fc.dashboard_buyer"))


# ------------------------------------------------------------------ farmer
@bp.route("/dashboard/farmer")
@role_required("farmer")
def dashboard_farmer():
    me, conn = current_user(), db.get_db()
    listings = conn.execute(
        """SELECT p.*, (SELECT filename FROM fc_product_images WHERE product_id=p.id ORDER BY position, id LIMIT 1) AS image,
                  (SELECT COUNT(*) FROM fc_requests WHERE product_id=p.id AND status IN ('pending','countered','accepted')) AS open_requests
           FROM fc_products p WHERE p.farmer_id=? ORDER BY p.id DESC""", (me["id"],)).fetchall()
    active = [p for p in listings if p["status"] == "active"]
    me_photo = conn.execute("SELECT photo FROM users WHERE id=?", (me["id"],)).fetchone()["photo"]
    counts = conn.execute(
        """SELECT (SELECT COUNT(*) FROM fc_requests WHERE farmer_id=? AND status='pending') AS incoming,
                  (SELECT COUNT(*) FROM fc_orders WHERE farmer_id=? AND status IN ('confirmed','arranged','packed','out')) AS pending_orders,
                  (SELECT COUNT(*) FROM fc_orders WHERE farmer_id=? AND status='completed') AS completed""",
        (me["id"],) * 3).fetchone()
    requests_ = conn.execute(
        """SELECT r.*, p.name AS product_name, b.name AS buyer_name, b.business_name FROM fc_requests r
           JOIN fc_products p ON p.id=r.product_id JOIN users b ON b.id=r.buyer_id
           WHERE r.farmer_id=? AND r.status IN ('pending','countered','accepted') ORDER BY r.updated_at DESC LIMIT 6""",
        (me["id"],)).fetchall()
    return render_template(
        "farmconnect/dashboard_farmer.html", fc_active="dash", listings=listings, requests=requests_, counts=counts,
        active_count=len(active), stock=sum(stock_kg(p) for p in active), badges=PRODUCT_BADGES, rbadges=REQUEST_BADGES,
        messages=recent_conversations(conn, me), matches=matching.requirements_for_farmer(conn, me["id"]),
        incomplete=not me["district"],
        me_row=conn.execute("SELECT * FROM users WHERE id=?", (me["id"],)).fetchone(), me_photo=me_photo)


@bp.route("/requirements/<int:rid>/offer", methods=["POST"])
@role_required("farmer")
def offer_send(rid):
    me, conn = current_user(), db.get_db()
    req = conn.execute("SELECT * FROM fc_requirements WHERE id=? AND status='open'", (rid,)).fetchone()
    if not req:
        abort(404)
    prod = conn.execute("SELECT * FROM fc_products WHERE id=? AND farmer_id=? AND status='active'",
                        (request.form.get("product_id", type=int), me["id"])).fetchone()
    price, qty = to_float(request.form.get("price")), to_float(request.form.get("quantity"))
    if not prod:
        flash("Choose one of your active listings to offer.", "danger")
    elif price is None or price <= 0 or qty is None or qty <= 0 or qty > stock_kg(prod):
        flash(f"Enter a price and a quantity up to the {fmt_qty(stock_kg(prod))} you have.", "danger")
    elif conn.execute("SELECT 1 FROM fc_offers WHERE requirement_id=? AND product_id=?", (rid, prod["id"])).fetchone():
        flash("You already sent an offer with this listing for this requirement.", "info")
    else:
        conn.execute("INSERT INTO fc_offers (requirement_id, product_id, farmer_id, price, quantity, note) VALUES (?,?,?,?,?,?)",
                     (rid, prod["id"], me["id"], price, qty, clean(request.form.get("note"), 300)))
        notify(conn, req["buyer_id"], f"{me['name']} offered {fmt_qty(qty)} of {prod['name']} at {inr(price)}/kg for your requirement.",
               url_for("fc.dashboard_buyer"))
        conn.commit()
        flash("Your offer was sent to the buyer.", "success")
    return redirect(url_for("fc.dashboard_farmer"))


# ------------------------------------------------------------------ buyer
@bp.route("/dashboard/buyer")
@role_required("buyer")
def dashboard_buyer():
    me, conn = current_user(), db.get_db()
    reqs = conn.execute("SELECT * FROM fc_requirements WHERE buyer_id=? ORDER BY (status='open') DESC, id DESC LIMIT 20",
                        (me["id"],)).fetchall()
    needs = []
    for r in reqs:
        needs.append({"r": r, "matches": matching.products_for_requirement(conn, r, 3) if r["status"] == "open" else []})
    offers = conn.execute(
        """SELECT o.*, p.name AS product_name, f.name AS farmer_name, f.verified AS farmer_verified, r.product AS wanted
           FROM fc_offers o JOIN fc_requirements r ON r.id=o.requirement_id JOIN fc_products p ON p.id=o.product_id
           JOIN users f ON f.id=o.farmer_id WHERE r.buyer_id=? AND o.status='pending' AND r.status='open' ORDER BY o.id DESC""",
        (me["id"],)).fetchall()
    counters = conn.execute(
        """SELECT r.*, p.name AS product_name, f.name AS farmer_name FROM fc_requests r JOIN fc_products p ON p.id=r.product_id
           JOIN users f ON f.id=r.farmer_id WHERE r.buyer_id=? AND r.status IN ('countered','accepted') ORDER BY r.updated_at DESC""",
        (me["id"],)).fetchall()
    active = conn.execute("SELECT * FROM fc_orders WHERE buyer_id=? AND status IN ('confirmed','arranged','packed','out') ORDER BY id DESC", (me["id"],)).fetchall()
    past = conn.execute("SELECT * FROM fc_orders WHERE buyer_id=? AND status IN ('completed','cancelled') ORDER BY id DESC LIMIT 8", (me["id"],)).fetchall()
    searches = conn.execute("SELECT query, category, MAX(id) AS last FROM fc_searches WHERE user_id=? GROUP BY query, category ORDER BY last DESC LIMIT 6",
                            (me["id"],)).fetchall()
    return render_template(
        "farmconnect/dashboard_buyer.html", fc_active="dash", needs=needs, offers=offers, counters=counters, active_orders=active,
        past_orders=past, searches=searches, business_name=me["business_name"], buyer_photo=me["photo"],
        buyer_verified=me["verified"], buyer_biz=" · ".join(x for x in (me["business_type"], me["business_name"], me["district"]) if x) or "Add your business details in your profile", badges=ORDER_BADGES, messages=recent_conversations(conn, me),
        categories=CATEGORIES, places=sorted(PLACES), units=UNITS, today=date.today().isoformat(),
        incomplete=not me["district"])


@bp.route("/requirements", methods=["POST"])
@role_required("buyer")
def requirement_create():
    me, conn = current_user(), db.get_db()
    f = request.form
    product = clean(f.get("product"), 80)
    unit = f.get("unit", "kg") if f.get("unit") in UNITS else "kg"
    qty = to_float(f.get("quantity"))
    max_price = to_float(f.get("max_price")) if f.get("max_price") else None
    district = f.get("district", "")
    needed = f.get("required_date", "")
    nd = parse_date(needed) if needed else None
    errors = []
    if not product:
        errors.append("Enter the product you need.")
    if qty is None or qty <= 0:
        errors.append("Enter the quantity you need.")
    if f.get("max_price") and (max_price is None or max_price <= 0):
        errors.append("The maximum budget must be a number above 0 (or leave it blank).")
    if district and district not in PLACES:
        errors.append("Choose a location from the list.")
    if needed and (not nd or nd < date.today()):
        errors.append("The required date must be today or later.")
    if errors:
        for e in errors:
            flash(e, "danger")
    else:
        conn.execute("""INSERT INTO fc_requirements (buyer_id, product, category, quantity, max_price, district, required_date, notes)
                        VALUES (?,?,?,?,?,?,?,?)""",
                     (me["id"], product, category_for(product), to_kg(qty, unit), max_price, district,
                      nd.isoformat() if nd else None, clean(f.get("notes"), 300)))
        conn.commit()
        flash("Your requirement is saved. Matching farmers appear below.", "success")
    return redirect(url_for("fc.dashboard_buyer"))


@bp.route("/requirements/<int:rid>/close", methods=["POST"])
@role_required("buyer")
def requirement_close(rid):
    conn = db.get_db()
    conn.execute("UPDATE fc_requirements SET status='closed' WHERE id=? AND buyer_id=?", (rid, current_user()["id"]))
    conn.commit()
    flash("Requirement closed.", "success")
    return redirect(url_for("fc.dashboard_buyer"))


@bp.route("/offers/<int:oid>/<action>", methods=["POST"])
@role_required("buyer")
def offer_respond(oid, action):
    me, conn = current_user(), db.get_db()
    o = conn.execute(
        """SELECT o.*, r.buyer_id, r.district, r.required_date, p.name AS product_name FROM fc_offers o
           JOIN fc_requirements r ON r.id=o.requirement_id JOIN fc_products p ON p.id=o.product_id
           WHERE o.id=? AND r.buyer_id=? AND o.status='pending'""", (oid, me["id"])).fetchone()
    if not o:
        abort(404)
    if action == "accept":
        try:
            order_id = create_order(conn, {"id": o["product_id"]}, me["id"], o["quantity"], o["price"], "pickup", o["required_date"])
        except ValueError as exc:
            conn.rollback()
            flash(str(exc), "danger")
            return redirect(url_for("fc.dashboard_buyer"))
        conn.execute("UPDATE fc_offers SET status='accepted' WHERE id=?", (oid,))
        conn.execute("UPDATE fc_requirements SET status='closed' WHERE id=?", (o["requirement_id"],))
        notify(conn, o["farmer_id"], f"{me['business_name'] or me['name']} accepted your offer. Order #{order_id} is confirmed: {fmt_qty(o['quantity'])} of {o['product_name']} at {inr(o['price'])}/kg.",
               url_for("fc.order_detail", oid=order_id))
        system_message(conn, o["farmer_id"], me["id"], o["product_id"], f"Offer accepted. Order #{order_id} confirmed: {fmt_qty(o['quantity'])} at {inr(o['price'])}/kg.")
        conn.commit()
        flash("Offer accepted and the order is created.", "success")
        return redirect(url_for("fc.order_detail", oid=order_id))
    if action == "decline":
        conn.execute("UPDATE fc_offers SET status='declined' WHERE id=?", (oid,))
        notify(conn, o["farmer_id"], f"{me['business_name'] or me['name']} declined your offer for {o['product_name']}.", url_for("fc.dashboard_farmer"))
        conn.commit()
        flash("Offer declined.", "success")
        return redirect(url_for("fc.dashboard_buyer"))
    abort(404)


# ------------------------------------------------------------------ profile
@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    me, conn = current_user(), db.get_db()
    can_switch = not conn.execute(
        """SELECT 1 FROM fc_products WHERE farmer_id=:u UNION SELECT 1 FROM fc_requests WHERE buyer_id=:u OR farmer_id=:u
           UNION SELECT 1 FROM fc_orders WHERE buyer_id=:u OR farmer_id=:u""", {"u": me["id"]}).fetchone()
    if request.method == "POST":
        f = request.form
        name = clean(f.get("name"), 80)
        phone_raw = clean(f.get("phone"), 20)
        phone = normalize_phone(phone_raw) if phone_raw else ""
        errors = []
        if not name:
            errors.append("Please enter your name.")
        if phone_raw and not phone:
            errors.append("Enter a 10-digit Indian mobile number (or leave it blank).")
        if f.get("district", "") not in PLACES:
            errors.append("Please choose your district or city.")
        role = me["role"]
        if can_switch and f.get("role") in ("farmer", "buyer"):
            role = f["role"]
        if role == "buyer" and (not clean(f.get("business_name"), 100) or f.get("business_type") not in BUSINESS_TYPES):
            errors.append("Buyers need a business name and business type.")
        photo = me["photo"]
        try:
            up = request.files.get("photo")
            if up and up.filename:
                new = uploads.save_image(up, "profiles")
                uploads.delete_image(photo, "profiles")
                photo = new
        except uploads.UploadError as exc:
            errors.append(str(exc))
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            conn.execute(
                """UPDATE users SET phone_verified = CASE WHEN phone = ? THEN phone_verified ELSE 0 END, name=?, phone=?, share_phone=?, district=?, village=?, business_name=?, business_type=?,
                   bio=?, photo=?, role=? WHERE id=?""",
                (phone, name, phone, 1 if (phone and f.get("share_phone")) else 0, f["district"], clean(f.get("village"), 80),
                 clean(f.get("business_name"), 100), f.get("business_type", "") if role == "buyer" else "",
                 clean(f.get("bio"), 400), photo, role, me["id"]))
            conn.commit()
            flash("Profile saved.", "success")
            return redirect(url_for("fc.dashboard"))
    return render_template("farmconnect/profile.html", fc_active="dash", places=sorted(PLACES),
                           business_types=BUSINESS_TYPES, can_switch=can_switch, me=me)


@bp.route("/farmer/<int:uid>")
def farmer_profile(uid):
    conn = db.get_db()
    f = conn.execute("SELECT * FROM users WHERE id=? AND role='farmer'", (uid,)).fetchone()
    if not f:
        abort(404)
    listings = conn.execute(
        """SELECT p.*, (SELECT filename FROM fc_product_images WHERE product_id=p.id ORDER BY position, id LIMIT 1) AS image
           FROM fc_products p WHERE p.farmer_id=? AND p.status='active' ORDER BY p.id DESC""", (uid,)).fetchall()
    completed = conn.execute("SELECT COUNT(*) FROM fc_orders WHERE farmer_id=? AND status='completed'", (uid,)).fetchone()[0]
    rating = conn.execute("SELECT AVG(rating) AS avg, COUNT(*) AS n FROM fc_reviews WHERE farmer_id=?", (uid,)).fetchone()
    reviews = conn.execute(
        """SELECT r.rating, r.comment, r.created_at, COALESCE(NULLIF(b.business_name,''), b.name) AS who
           FROM fc_reviews r JOIN users b ON b.id=r.buyer_id WHERE r.farmer_id=? ORDER BY r.id DESC LIMIT 10""", (uid,)).fetchall()
    return render_template("farmconnect/farmer_profile.html", fc_active="market", f=f, listings=listings, completed=completed,
                           rating=rating, reviews=reviews)
