"""Marketplace search, product pages, product CRUD, listing reports."""
from datetime import date

from flask import abort, flash, redirect, render_template, request, url_for

import db
from . import uploads
from .bp import bp
from .constants import (CATEGORIES, DELIVERY_METHODS, GRADES, PLACES, REPORT_REASONS, UNITS)
from .utils import (clean, current_user, distance_km, from_kg, login_required, parse_date, role_required,
                    to_float, to_kg, whatsapp_url)

PAGE_SIZE = 12


def stock_kg(p):
    return round(p["quantity"] * UNITS.get(p["unit"], 1.0), 3)


# ------------------------------------------------------------------ marketplace
@bp.route("/marketplace")
def marketplace():
    conn = db.get_db()
    a = request.args
    q, category, near = clean(a.get("q"), 60), a.get("category", ""), a.get("near", "")
    district = a.get("district", "")
    min_price, max_price = to_float(a.get("min_price")), to_float(a.get("max_price"))
    min_qty = to_float(a.get("min_qty"))
    sort = a.get("sort", "newest")
    page = max(1, int(a.get("page", 1)) if a.get("page", "1").isdigit() else 1)

    where, params = ["p.status = 'active'"], []
    if q:
        where.append("(p.name LIKE ? OR p.description LIKE ? OR u.name LIKE ?)")
        params += [f"%{q}%"] * 3
    if category in CATEGORIES:
        where.append("p.category = ?")
        params.append(category)
    if district in PLACES:
        where.append("p.district = ?")
        params.append(district)
    if min_price is not None:
        where.append("p.price >= ?")
        params.append(min_price)
    if max_price is not None:
        where.append("p.price <= ?")
        params.append(max_price)
    rows = conn.execute(
        f"""SELECT p.*, u.name AS farmer_name, u.verified AS farmer_verified,
                   (SELECT filename FROM fc_product_images WHERE product_id = p.id ORDER BY position, id LIMIT 1) AS image
            FROM fc_products p JOIN users u ON u.id = p.farmer_id WHERE {' AND '.join(where)}""", params).fetchall()

    items = []
    for r in rows:
        kg = stock_kg(r)
        if min_qty is not None and kg < min_qty:
            continue
        d = distance_km(near, r["district"]) if near in PLACES else None
        items.append({"p": r, "kg": kg, "distance": d})

    if sort == "price_asc":
        items.sort(key=lambda i: i["p"]["price"])
    elif sort == "price_desc":
        items.sort(key=lambda i: -i["p"]["price"])
    elif sort == "distance" and near in PLACES:
        items.sort(key=lambda i: (i["distance"] is None, i["distance"] or 0))
    else:
        sort = "newest"
        items.sort(key=lambda i: -i["p"]["id"])

    total = len(items)
    pages = max(1, -(-total // PAGE_SIZE))
    page = min(page, pages)
    items = items[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]

    me = current_user()
    if me and me["role"] == "buyer" and (q or category) and page == 1:
        last = conn.execute("SELECT query, category FROM fc_searches WHERE user_id=? ORDER BY id DESC LIMIT 1",
                            (me["id"],)).fetchone()
        if not last or (last["query"], last["category"]) != (q, category):
            conn.execute("INSERT INTO fc_searches (user_id, query, category) VALUES (?,?,?)", (me["id"], q, category))
            conn.commit()

    qs = {k: v for k, v in request.args.items() if k != "page" and v}
    return render_template("farmconnect/marketplace.html", fc_active="market", items=items, total=total, page=page,
                           pages=pages, qs=qs, qs_nocat={k: v for k, v in qs.items() if k != "category"}, f=a, sort=sort, categories=CATEGORIES, places=sorted(PLACES),
                           near=near if near in PLACES else "")


# ------------------------------------------------------------------ product detail
def product_or_404(pid):
    row = db.get_db().execute(
        """SELECT p.*, u.name AS farmer_name, u.verified AS farmer_verified, u.created_at AS farmer_since,
                  u.business_name AS farm_name, u.bio AS farmer_bio, u.photo AS farmer_photo, u.district AS farmer_district,
                  u.phone AS farmer_phone, u.share_phone AS farmer_share_phone
           FROM fc_products p JOIN users u ON u.id = p.farmer_id WHERE p.id = ?""", (pid,)).fetchone()
    if not row:
        abort(404)
    return row


@bp.route("/product/<int:pid>")
def product(pid):
    conn = db.get_db()
    p = product_or_404(pid)
    me = current_user()
    mine = bool(me and me["id"] == p["farmer_id"])
    if p["status"] != "active" and not mine:
        abort(404)
    images = conn.execute("SELECT * FROM fc_product_images WHERE product_id=? ORDER BY position, id", (pid,)).fetchall()
    farmer_stats = conn.execute(
        """SELECT (SELECT COUNT(*) FROM fc_products WHERE farmer_id=? AND status='active') AS listings,
                  (SELECT COUNT(*) FROM fc_orders WHERE farmer_id=? AND status='completed') AS completed""",
        (p["farmer_id"], p["farmer_id"])).fetchone()
    wa = None
    if me and not mine:    # only signed-in people see a contact link, and only if the farmer agreed to it
        farmer_row = {"phone": p["farmer_phone"], "share_phone": p["farmer_share_phone"]}
        wa = whatsapp_url(farmer_row, f"Hello {p['farmer_name']}, I found your listing \"{p['name']}\" "
                                      f"({p['price']:g} Rs/kg) on Farm Connect and would like to know more.")
    open_request = None
    if me and me["role"] == "buyer":
        open_request = conn.execute(
            "SELECT id FROM fc_requests WHERE product_id=? AND buyer_id=? AND status IN ('pending','countered','accepted')",
            (pid, me["id"])).fetchone()
    return render_template("farmconnect/product.html", fc_active="market", p=p, images=images, mine=mine,
                           stock=stock_kg(p), stats=farmer_stats, wa=wa, open_request=open_request,
                           delivery=DELIVERY_METHODS, reasons=REPORT_REASONS, today=date.today().isoformat(),
                           category_icon=CATEGORIES.get(p["category"], "bi-box-seam"))


# ------------------------------------------------------------------ create / edit
def parse_product_form(form, existing=None):
    errors, v = [], {}
    v["name"] = clean(form.get("name"), 80)
    if not v["name"]:
        errors.append("Please enter the product name.")
    v["category"] = form.get("category", "")
    if v["category"] not in CATEGORIES:
        errors.append("Please choose a category.")
    unit = form.get("unit", "kg")
    if unit not in UNITS:
        errors.append("Please choose a unit.")
        unit = "kg"
    v["unit"] = unit
    qty = to_float(form.get("quantity"))
    if qty is None or qty <= 0 or qty > 1_000_000:
        errors.append("Enter the available quantity as a number above 0.")
        qty = 0
    v["quantity"] = qty
    price = to_float(form.get("price"))
    if price is None or price <= 0 or price > 100000:
        errors.append("Enter the price per kg in rupees (above 0).")
        price = 0
    v["price"] = price
    min_order = to_float(form.get("min_order"), 1)
    if min_order is None or min_order <= 0:
        errors.append("Minimum order must be above 0 kg.")
        min_order = 1
    if qty and to_kg(qty, unit) < min_order:
        errors.append("Minimum order cannot be more than the available quantity.")
    v["min_order"] = min_order
    hd = form.get("harvest_date", "")
    d = parse_date(hd) if hd else None
    if hd and (not d or d > date.today()):
        errors.append("Harvest date must be a real date, today or earlier.")
    v["harvest_date"] = d.isoformat() if d else None
    v["grade"] = form.get("grade", "A")
    if v["grade"] not in GRADES:
        errors.append("Please choose a quality grade.")
    v["district"] = form.get("district", "")
    if v["district"] not in PLACES:
        errors.append("Please choose the farm's district or city.")
    v["village"] = clean(form.get("village"), 80)
    v["description"] = clean(form.get("description"), 1500)
    return v, errors


def save_new_images(conn, pid, files, already):
    saved = 0
    files = [f for f in files if f and f.filename]
    if already + len(files) > uploads.config.MAX_PRODUCT_IMAGES:
        raise uploads.UploadError(f"A listing can have at most {uploads.config.MAX_PRODUCT_IMAGES} photos.")
    names = [uploads.save_image(f) for f in files]            # validate everything before touching the database
    for i, fname in enumerate(names):
        conn.execute("INSERT INTO fc_product_images (product_id, filename, position) VALUES (?,?,?)",
                     (pid, fname, already + i))
        saved += 1
    return saved


@bp.route("/product/new", methods=["GET", "POST"])
@role_required("farmer")
def product_new():
    me = current_user()
    form = request.form if request.method == "POST" else {"district": me["district"], "village": me["village"], "unit": "kg", "grade": "A"}
    if request.method == "POST":
        v, errors = parse_product_form(request.form)
        if not errors:
            conn = db.get_db()
            try:
                cur = conn.execute(
                    """INSERT INTO fc_products (farmer_id, name, category, quantity, unit, price, min_order, harvest_date,
                                                grade, district, village, description) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (me["id"], v["name"], v["category"], v["quantity"], v["unit"], v["price"], v["min_order"],
                     v["harvest_date"], v["grade"], v["district"], v["village"], v["description"]))
                save_new_images(conn, cur.lastrowid, request.files.getlist("photos"), 0)
                conn.commit()
                flash("Your product is now live on the marketplace.", "success")
                return redirect(url_for("fc.product", pid=cur.lastrowid))
            except uploads.UploadError as exc:
                conn.rollback()
                errors.append(str(exc))
        for e in errors:
            flash(e, "danger")
    return render_template("farmconnect/product_form.html", fc_active="dash", form=form, editing=None, images=[],
                           categories=CATEGORIES, units=UNITS, grades=GRADES, places=sorted(PLACES),
                           today=date.today().isoformat())


def own_product(pid):
    me = current_user()
    p = db.get_db().execute("SELECT * FROM fc_products WHERE id=?", (pid,)).fetchone()
    if not p:
        abort(404)
    if p["farmer_id"] != me["id"]:
        abort(403)
    return p


@bp.route("/product/<int:pid>/edit", methods=["GET", "POST"])
@role_required("farmer")
def product_edit(pid):
    p = own_product(pid)
    conn = db.get_db()
    images = conn.execute("SELECT * FROM fc_product_images WHERE product_id=? ORDER BY position, id", (pid,)).fetchall()
    form = request.form if request.method == "POST" else dict(p)
    if request.method == "POST":
        v, errors = parse_product_form(request.form, p)
        if not errors:
            try:
                for img in images:                                   # remove ticked photos
                    if request.form.get(f"remove_{img['id']}"):
                        conn.execute("DELETE FROM fc_product_images WHERE id=?", (img["id"],))
                kept = conn.execute("SELECT COUNT(*) FROM fc_product_images WHERE product_id=?", (pid,)).fetchone()[0]
                save_new_images(conn, pid, request.files.getlist("photos"), kept)
                status = p["status"]
                if status == "soldout" and to_kg(v["quantity"], v["unit"]) > 0:
                    status = "active"
                conn.execute(
                    """UPDATE fc_products SET name=?, category=?, quantity=?, unit=?, price=?, min_order=?, harvest_date=?,
                       grade=?, district=?, village=?, description=?, status=?, updated_at=datetime('now') WHERE id=?""",
                    (v["name"], v["category"], v["quantity"], v["unit"], v["price"], v["min_order"], v["harvest_date"],
                     v["grade"], v["district"], v["village"], v["description"], status, pid))
                conn.commit()
                for img in images:
                    if request.form.get(f"remove_{img['id']}"):
                        uploads.delete_image(img["filename"])
                flash("Listing updated.", "success")
                return redirect(url_for("fc.product", pid=pid))
            except uploads.UploadError as exc:
                conn.rollback()
                errors.append(str(exc))
        for e in errors:
            flash(e, "danger")
    return render_template("farmconnect/product_form.html", fc_active="dash", form=form, editing=p, images=images,
                           categories=CATEGORIES, units=UNITS, grades=GRADES, places=sorted(PLACES),
                           today=date.today().isoformat())


@bp.route("/product/<int:pid>/pause", methods=["POST"])
@role_required("farmer")
def product_pause(pid):
    p = own_product(pid)
    new = "paused" if p["status"] == "active" else "active"
    if new == "active" and stock_kg(p) <= 0:
        flash("Add stock before reactivating this listing.", "warning")
    else:
        db.get_db().execute("UPDATE fc_products SET status=?, updated_at=datetime('now') WHERE id=?", (new, pid))
        db.get_db().commit()
        flash("Listing paused. Buyers can no longer see it." if new == "paused" else "Listing is live again.", "success")
    return redirect(request.form.get("next") or url_for("fc.dashboard"))


@bp.route("/product/<int:pid>/delete", methods=["POST"])
@role_required("farmer")
def product_delete(pid):
    p = own_product(pid)
    conn = db.get_db()
    live = conn.execute("SELECT COUNT(*) FROM fc_orders WHERE product_id=? AND status IN ('confirmed','arranged','packed','out')",
                        (pid,)).fetchone()[0]
    if live:
        flash("This listing has active orders. Complete or cancel them first, or pause the listing instead.", "warning")
        return redirect(url_for("fc.dashboard"))
    files = [r["filename"] for r in conn.execute("SELECT filename FROM fc_product_images WHERE product_id=?", (pid,))]
    conn.execute("DELETE FROM fc_products WHERE id=?", (pid,))
    conn.commit()
    for f in files:
        uploads.delete_image(f)
    flash("Listing deleted.", "success")
    return redirect(url_for("fc.dashboard"))


@bp.route("/product/<int:pid>/report", methods=["POST"])
@login_required
def product_report(pid):
    p = product_or_404(pid)
    reason = request.form.get("reason", "")
    if reason not in REPORT_REASONS:
        flash("Please choose a reason for the report.", "danger")
    else:
        conn = db.get_db()
        conn.execute("INSERT INTO fc_reports (reporter_id, product_id, reason, details) VALUES (?,?,?,?)",
                     (current_user()["id"], pid, reason, clean(request.form.get("details"), 500)))
        conn.commit()
        flash("Thank you. The listing has been reported for review.", "success")
    return redirect(url_for("fc.product", pid=pid))
