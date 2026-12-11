"""Purchase requests, negotiation, orders and notifications.

Flow:  buyer sends request (pending) -> farmer accepts / rejects / counters
       -> buyer confirms (or counters back) -> order created (confirmed) -> farmer arranges delivery (arranged)
       -> completed.  Stock is reserved when the order is created and given back if it is cancelled."""
from datetime import date

from flask import abort, flash, jsonify, redirect, render_template, request, url_for

import db
from .bp import bp
from .constants import DELIVERY_METHODS, ORDER_BADGES, REQUEST_BADGES, UNITS
from .realtime import push
from .utils import (clean, current_user, fmt_qty, get_conversation, inr, login_required, notify, parse_date,
                    role_required, system_message, to_float, whatsapp_url)


OPEN_ORDER = ("confirmed", "arranged", "packed", "out")


def stock_kg(p):
    return round(p["quantity"] * UNITS.get(p["unit"], 1.0), 3)


def _set_stock(conn, product, new_kg):
    unit = UNITS.get(product["unit"], 1.0)
    qty = round(max(new_kg, 0) / unit, 4)
    status = product["status"]
    if new_kg <= 0.0001:
        qty, status = 0, ("soldout" if status == "active" else status)
    elif status == "soldout":
        status = "active"
    conn.execute("UPDATE fc_products SET quantity=?, status=?, updated_at=datetime('now') WHERE id=?",
                 (qty, status, product["id"]))


def create_order(conn, product, buyer_id, qty_kg, price, method, needed_by, request_id=None):
    """Create an order and reserve the stock. Returns the new order id, or raises ValueError with a plain message."""
    fresh = conn.execute("SELECT * FROM fc_products WHERE id=?", (product["id"],)).fetchone()
    if not fresh or fresh["status"] not in ("active", "paused"):
        raise ValueError("This product is no longer available.")
    if qty_kg > stock_kg(fresh) + 1e-6:
        raise ValueError(f"Only {fmt_qty(stock_kg(fresh))} is left in stock.")
    cur = conn.execute(
        """INSERT INTO fc_orders (request_id, product_id, product_name, buyer_id, farmer_id, quantity, price,
                                  delivery_method, delivery_date) VALUES (?,?,?,?,?,?,?,?,?)""",
        (request_id, fresh["id"], fresh["name"], buyer_id, fresh["farmer_id"], qty_kg, price, method, needed_by))
    _set_stock(conn, fresh, stock_kg(fresh) - qty_kg)
    return cur.lastrowid


def _party(row, me):
    """(other person's id, 'farmer'|'buyer' role of me) for a request or order row."""
    return (row["buyer_id"], "farmer") if me["id"] == row["farmer_id"] else (row["farmer_id"], "buyer")


def _load_request(rid):
    r = db.get_db().execute(
        """SELECT r.*, p.name AS product_name, p.unit AS unit, p.quantity AS stock_qty, p.price AS list_price,
                  p.min_order AS min_order, p.status AS product_status, p.district AS product_district,
                  f.name AS farmer_name, f.verified AS farmer_verified, f.phone AS farmer_phone, f.share_phone AS farmer_share,
                  b.name AS buyer_name, b.business_name AS business_name, b.business_type AS business_type,
                  b.district AS buyer_district, b.verified AS buyer_verified, b.phone AS buyer_phone, b.share_phone AS buyer_share
           FROM fc_requests r JOIN fc_products p ON p.id = r.product_id
           JOIN users f ON f.id = r.farmer_id JOIN users b ON b.id = r.buyer_id WHERE r.id = ?""", (rid,)).fetchone()
    me = current_user()
    if not r:
        abort(404)
    if me["id"] not in (r["farmer_id"], r["buyer_id"]):
        abort(403)
    return r


def _touch(conn, rid, status, actor, **fields):
    sets = ["status=?", "last_actor=?", "updated_at=datetime('now')"] + [f"{k}=?" for k in fields]
    conn.execute(f"UPDATE fc_requests SET {', '.join(sets)} WHERE id=?", [status, actor, *fields.values(), rid])


# ------------------------------------------------------------------ sending a request
@bp.route("/product/<int:pid>/request", methods=["POST"])
@role_required("buyer")
def request_send(pid):
    me, conn = current_user(), db.get_db()
    p = conn.execute("SELECT * FROM fc_products WHERE id=?", (pid,)).fetchone()
    if not p or p["status"] != "active":
        abort(404)
    back = redirect(url_for("fc.product", pid=pid))
    qty, price = to_float(request.form.get("quantity")), to_float(request.form.get("price"), p["price"])
    method = request.form.get("delivery_method", "pickup")
    needed = request.form.get("needed_by", "")
    nd = parse_date(needed) if needed else None
    errors = []
    if qty is None or qty <= 0:
        errors.append("Enter how many kg you need.")
    elif qty < p["min_order"]:
        errors.append(f"The minimum order for this product is {p['min_order']:g} kg.")
    elif qty > stock_kg(p):
        errors.append(f"Only {fmt_qty(stock_kg(p))} is available.")
    if price is None or price <= 0:
        errors.append("Enter the price per kg you offer.")
    if method not in DELIVERY_METHODS:
        errors.append("Choose pickup or delivery.")
    if needed and (not nd or nd < date.today()):
        errors.append("The date you need it by must be today or later.")
    if errors:
        for e in errors:
            flash(e, "danger")
        return back
    existing = conn.execute("SELECT id FROM fc_requests WHERE product_id=? AND buyer_id=? AND status IN ('pending','countered','accepted')",
                            (pid, me["id"])).fetchone()
    if existing:
        flash("You already have an open request for this product.", "info")
        return redirect(url_for("fc.request_detail", rid=existing["id"]))
    note = clean(request.form.get("note"), 500)
    cur = conn.execute(
        """INSERT INTO fc_requests (product_id, buyer_id, farmer_id, quantity, price, delivery_method, needed_by, note, last_actor)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        (pid, me["id"], p["farmer_id"], qty, price, method, nd.isoformat() if nd else None, note, me["id"]))
    rid = cur.lastrowid
    who = me["business_name"] or me["name"]
    notify(conn, p["farmer_id"], f"New purchase request from {who}: {fmt_qty(qty)} of {p['name']} at {inr(price)}/kg.",
           url_for("fc.request_detail", rid=rid))
    system_message(conn, p["farmer_id"], me["id"], pid,
                   f"Purchase request sent: {fmt_qty(qty)} of {p['name']} at {inr(price)}/kg.")
    conn.commit()
    push(p["farmer_id"], "notification", {"text": "New purchase request"})
    flash("Your purchase request has been sent to the farmer.", "success")
    return redirect(url_for("fc.request_detail", rid=rid))


# ------------------------------------------------------------------ request pages
@bp.route("/requests")
@login_required
def requests_list():
    me, conn = current_user(), db.get_db()
    col = "farmer_id" if me["role"] == "farmer" else "buyer_id"
    rows = conn.execute(
        f"""SELECT r.*, p.name AS product_name, f.name AS farmer_name, b.name AS buyer_name, b.business_name
            FROM fc_requests r JOIN fc_products p ON p.id=r.product_id JOIN users f ON f.id=r.farmer_id
            JOIN users b ON b.id=r.buyer_id WHERE r.{col}=? ORDER BY r.updated_at DESC, r.id DESC""", (me["id"],)).fetchall()
    return render_template("farmconnect/requests.html", fc_active="requests", rows=rows, badges=REQUEST_BADGES)


@bp.route("/requests/<int:rid>")
@login_required
def request_detail(rid):
    me = current_user()
    r = _load_request(rid)
    am_farmer = me["id"] == r["farmer_id"]
    other = {"phone": r["buyer_phone"], "share_phone": r["buyer_share"]} if am_farmer else \
            {"phone": r["farmer_phone"], "share_phone": r["farmer_share"]}
    wa = whatsapp_url(other, f"Hello, about the Farm Connect request #{rid} for {r['product_name']} "
                             f"({fmt_qty(r['quantity'])} at {inr(r['price'])}/kg).")
    waiting_on_me = (r["status"] == "pending" and am_farmer) or (r["status"] == "countered" and not am_farmer) \
        or (r["status"] == "accepted" and not am_farmer)
    order = db.get_db().execute("SELECT id FROM fc_orders WHERE request_id=?", (rid,)).fetchone()
    return render_template("farmconnect/request_detail.html", fc_active="requests", r=r, am_farmer=am_farmer, wa=wa,
                           badge=REQUEST_BADGES[r["status"]], waiting_on_me=waiting_on_me, order=order,
                           delivery=DELIVERY_METHODS, stock=round(r["stock_qty"] * UNITS.get(r["unit"], 1), 3),
                           today=date.today().isoformat())


@bp.route("/requests/<int:rid>/<action>", methods=["POST"])
@login_required
def request_action(rid, action):
    me, conn = current_user(), db.get_db()
    r = _load_request(rid)
    am_farmer = me["id"] == r["farmer_id"]
    other_id = r["buyer_id"] if am_farmer else r["farmer_id"]
    link = url_for("fc.request_detail", rid=rid)
    detail = url_for("fc.request_detail", rid=rid)
    status = r["status"]
    pname = r["product_name"]

    def done(msg, kind="success"):
        flash(msg, kind)
        return redirect(detail)

    if status in ("rejected", "withdrawn", "confirmed"):
        return done("This request is already closed.", "warning")

    if action == "accept" and am_farmer and status == "pending":
        _touch(conn, rid, "accepted", me["id"])
        notify(conn, other_id, f"{me['name']} accepted your request for {pname} at {inr(r['price'])}/kg. Please confirm the order.", link)
        system_message(conn, r["farmer_id"], r["buyer_id"], r["product_id"], f"Farmer accepted: {fmt_qty(r['quantity'])} at {inr(r['price'])}/kg. Waiting for the buyer to confirm.")
        msg = "Request accepted. The buyer can now confirm the order."
    elif action == "reject" and am_farmer and status in ("pending", "countered"):
        _touch(conn, rid, "rejected", me["id"])
        notify(conn, other_id, f"{me['name']} declined your request for {pname}.", link)
        system_message(conn, r["farmer_id"], r["buyer_id"], r["product_id"], "Farmer declined the request.")
        msg = "Request rejected."
    elif action == "counter" and status in ("pending", "countered") and (
            (am_farmer and status == "pending") or (not am_farmer and status == "countered")):
        price, qty = to_float(request.form.get("price")), to_float(request.form.get("quantity"), r["quantity"])
        if price is None or price <= 0 or qty is None or qty <= 0:
            return done("Enter a valid price and quantity.", "danger")
        if qty < r["min_order"] or qty > stock_kg({"quantity": r["stock_qty"], "unit": r["unit"]}):
            return done(f"Quantity must be between {r['min_order']:g} kg and the stock available.", "danger")
        new_status = "countered" if am_farmer else "pending"
        _touch(conn, rid, new_status, me["id"], price=price, quantity=qty)
        note = clean(request.form.get("note"), 300)
        notify(conn, other_id, f"{me['name']} proposed {inr(price)}/kg for {fmt_qty(qty)} of {pname}.", link)
        system_message(conn, r["farmer_id"], r["buyer_id"], r["product_id"],
                       f"{'Farmer' if am_farmer else 'Buyer'} proposed {fmt_qty(qty)} at {inr(price)}/kg." + (f" Note: {note}" if note else ""))
        msg = "Your counter-offer has been sent."
    elif action == "confirm" and not am_farmer and status in ("accepted", "countered"):
        try:
            oid = create_order(conn, {"id": r["product_id"]}, r["buyer_id"], r["quantity"], r["price"],
                               r["delivery_method"], r["needed_by"], rid)
        except ValueError as exc:
            conn.rollback()
            return done(str(exc), "danger")
        _touch(conn, rid, "confirmed", me["id"])
        notify(conn, other_id, f"Order #{oid} confirmed: {fmt_qty(r['quantity'])} of {pname} at {inr(r['price'])}/kg. Please arrange delivery or pickup.",
               url_for("fc.order_detail", oid=oid))
        system_message(conn, r["farmer_id"], r["buyer_id"], r["product_id"],
                       f"Order #{oid} confirmed: {fmt_qty(r['quantity'])} of {pname} at {inr(r['price'])}/kg.")
        conn.commit()
        flash("Order confirmed. The farmer will arrange delivery or pickup.", "success")
        return redirect(url_for("fc.order_detail", oid=oid))
    elif action == "withdraw" and not am_farmer and status in ("pending", "countered", "accepted"):
        _touch(conn, rid, "withdrawn", me["id"])
        notify(conn, other_id, f"{me['name']} withdrew the request for {pname}.", link)
        system_message(conn, r["farmer_id"], r["buyer_id"], r["product_id"], "Buyer withdrew the request.")
        msg = "Request withdrawn."
    else:
        return done("That action is not available right now.", "warning")
    conn.commit()
    push(other_id, "notification", {"text": "Request updated"})
    return done(msg)


# ------------------------------------------------------------------ orders
def _load_order(oid):
    o = db.get_db().execute(
        """SELECT o.*, f.name AS farmer_name, f.verified AS farmer_verified, f.phone AS farmer_phone, f.share_phone AS farmer_share,
                  b.name AS buyer_name, b.business_name, b.business_type, b.verified AS buyer_verified,
                  b.phone AS buyer_phone, b.share_phone AS buyer_share
           FROM fc_orders o JOIN users f ON f.id=o.farmer_id JOIN users b ON b.id=o.buyer_id WHERE o.id=?""", (oid,)).fetchone()
    me = current_user()
    if not o:
        abort(404)
    if me["id"] not in (o["farmer_id"], o["buyer_id"]):
        abort(403)
    return o


@bp.route("/orders")
@login_required
def orders_list():
    me = current_user()
    col = "farmer_id" if me["role"] == "farmer" else "buyer_id"
    rows = db.get_db().execute(
        f"""SELECT o.*, f.name AS farmer_name, b.name AS buyer_name, b.business_name FROM fc_orders o
            JOIN users f ON f.id=o.farmer_id JOIN users b ON b.id=o.buyer_id WHERE o.{col}=? ORDER BY o.id DESC""",
        (me["id"],)).fetchall()
    return render_template("farmconnect/orders.html", fc_active="orders", rows=rows, badges=ORDER_BADGES)


@bp.route("/orders/<int:oid>")
@login_required
def order_detail(oid):
    me = current_user()
    o = _load_order(oid)
    am_farmer = me["id"] == o["farmer_id"]
    other = {"phone": o["buyer_phone"], "share_phone": o["buyer_share"]} if am_farmer else \
            {"phone": o["farmer_phone"], "share_phone": o["farmer_share"]}
    wa = whatsapp_url(other, f"Hello, about Farm Connect order #{oid}: {fmt_qty(o['quantity'])} of {o['product_name']}.")
    steps = ["confirmed", "arranged", "packed", "out", "completed"]
    conn = db.get_db()
    review = conn.execute("SELECT * FROM fc_reviews WHERE order_id=?", (oid,)).fetchone()
    return render_template("farmconnect/order_detail.html", fc_active="orders", o=o, am_farmer=am_farmer, wa=wa,
                           badge=ORDER_BADGES[o["status"]], steps=steps, delivery=DELIVERY_METHODS,
                           today=date.today().isoformat(),
                           total=(o["delivered_qty"] if o["status"] == "completed" and o["delivered_qty"] is not None else o["quantity"]) * o["price"],
                           review=review)


@bp.route("/orders/<int:oid>/<action>", methods=["POST"])
@login_required
def order_action(oid, action):
    me, conn = current_user(), db.get_db()
    o = _load_order(oid)
    am_farmer = me["id"] == o["farmer_id"]
    other_id = o["buyer_id"] if am_farmer else o["farmer_id"]
    link = url_for("fc.order_detail", oid=oid)
    back = redirect(link)

    if o["status"] in ("completed", "cancelled"):
        flash("This order is already closed.", "warning")
        return back
    if action == "arrange" and am_farmer:
        method = request.form.get("delivery_method", "")
        d = request.form.get("delivery_date", "")
        dd = parse_date(d)
        if method not in DELIVERY_METHODS or not dd or dd < date.today():
            flash("Choose pickup or delivery and a date that is today or later.", "danger")
            return back
        note = clean(request.form.get("delivery_note"), 300)
        conn.execute("UPDATE fc_orders SET status='arranged', delivery_method=?, delivery_date=?, delivery_note=?, updated_at=datetime('now') WHERE id=?",
                     (method, dd.isoformat(), note, oid))
        notify(conn, other_id, f"{me['name']} arranged {'pickup' if method == 'pickup' else 'delivery'} for order #{oid} on {dd.strftime('%d %b %Y')}.", link)
        system_message(conn, o["farmer_id"], o["buyer_id"], o["product_id"],
                       f"Order #{oid}: {'pickup' if method == 'pickup' else 'delivery'} arranged for {dd.strftime('%d %b %Y')}." + (f" {note}" if note else ""))
        msg = "Delivery details saved and the buyer has been told."
    elif action in ("pack", "dispatch") and am_farmer and o["status"] in OPEN_ORDER:
        new = "packed" if action == "pack" else "out"
        order_ = ["confirmed", "arranged", "packed", "out"]
        if order_.index(new) <= order_.index(o["status"]):
            flash("That step has already been done.", "warning")
            return back
        conn.execute("UPDATE fc_orders SET status=?, updated_at=datetime('now') WHERE id=?", (new, oid))
        label = "has been packed" if new == "packed" else ("is out for delivery" if o["delivery_method"] != "pickup" else "is ready for pickup")
        notify(conn, other_id, f"Order #{oid} {label}.", link)
        system_message(conn, o["farmer_id"], o["buyer_id"], o["product_id"], f"Order #{oid} {label}.")
        msg = "Order updated and the buyer has been told."
    elif action == "complete" and o["status"] in OPEN_ORDER:
        # Stock was reserved when the order was confirmed. Now that the goods have changed hands the sale is final:
        # it is added to the product's "sold" total, and any kg that were NOT delivered go back into stock.
        delivered = o["quantity"]
        if am_farmer:
            d = to_float(request.form.get("delivered_qty"), o["quantity"])
            if d is None or d < 0 or d > o["quantity"] + 1e-9:
                flash(f"Delivered quantity must be between 0 and {fmt_qty(o['quantity'])}.", "danger")
                return back
            delivered = d
        prod = conn.execute("SELECT * FROM fc_products WHERE id=?", (o["product_id"],)).fetchone()
        short = round(o["quantity"] - delivered, 4)
        if prod:
            if short > 0:
                _set_stock(conn, prod, stock_kg(prod) + short)
            conn.execute("UPDATE fc_products SET sold_qty = sold_qty + ?, updated_at=datetime('now') WHERE id=?",
                         (delivered, prod["id"]))
        conn.execute("UPDATE fc_orders SET status='completed', delivered_qty=?, completed_at=datetime('now'), updated_at=datetime('now') WHERE id=?",
                     (delivered, oid))
        notify(conn, other_id, f"Order #{oid} was marked delivered ({fmt_qty(delivered)}) by {me['name']}.", link)
        system_message(conn, o["farmer_id"], o["buyer_id"], o["product_id"], f"Order #{oid} completed: {fmt_qty(delivered)} delivered.")
        msg = "Order completed. Stock and sales totals are updated." if short <= 0 else \
              f"Order completed. {fmt_qty(short)} that was not delivered went back into stock."
    elif action == "cancel" and o["status"] in ("confirmed", "arranged", "packed"):
        prod = conn.execute("SELECT * FROM fc_products WHERE id=?", (o["product_id"],)).fetchone()
        if prod:
            _set_stock(conn, prod, stock_kg(prod) + o["quantity"])          # give the stock back
        conn.execute("UPDATE fc_orders SET status='cancelled', updated_at=datetime('now') WHERE id=?", (oid,))
        notify(conn, other_id, f"Order #{oid} was cancelled by {me['name']}.", link)
        system_message(conn, o["farmer_id"], o["buyer_id"], o["product_id"], f"Order #{oid} cancelled.")
        msg = "Order cancelled and the stock was returned to the listing."
    else:
        flash("That action is not available right now.", "warning")
        return back
    conn.commit()
    push(other_id, "notification", {"text": "Order updated"})
    flash(msg, "success")
    return back


@bp.route("/orders/<int:oid>/review", methods=["POST"])
@role_required("buyer")
def order_review(oid):
    me, conn = current_user(), db.get_db()
    o = _load_order(oid)
    back = redirect(url_for("fc.order_detail", oid=oid))
    if o["buyer_id"] != me["id"] or o["status"] != "completed":
        flash("You can review a farmer after your order is completed.", "warning")
        return back
    if conn.execute("SELECT 1 FROM fc_reviews WHERE order_id=?", (oid,)).fetchone():
        flash("You have already reviewed this order.", "info")
        return back
    try:
        rating = int(request.form.get("rating", ""))
    except ValueError:
        rating = 0
    if not 1 <= rating <= 5:
        flash("Please choose 1 to 5 stars.", "danger")
        return back
    conn.execute("INSERT INTO fc_reviews (order_id, buyer_id, farmer_id, rating, comment) VALUES (?,?,?,?,?)",
                 (oid, me["id"], o["farmer_id"], rating, clean(request.form.get("comment"), 500)))
    notify(conn, o["farmer_id"], f"{me['business_name'] or me['name']} rated order #{oid}: {rating} of 5 stars.",
           url_for("fc.order_detail", oid=oid))
    conn.commit()
    flash("Thank you for your review.", "success")
    return back


# ------------------------------------------------------------------ notifications
@bp.route("/notifications")
@login_required
def notifications():
    me, conn = current_user(), db.get_db()
    rows = conn.execute("SELECT * FROM fc_notifications WHERE user_id=? ORDER BY id DESC LIMIT 100", (me["id"],)).fetchall()
    unread_ids = [r["id"] for r in rows if not r["read_at"]]
    page = render_template("farmconnect/notifications.html", fc_active="", rows=rows)
    if unread_ids:      # mark as read after the page has been built, so the unread ones show as new once
        conn.execute("UPDATE fc_notifications SET read_at=datetime('now') WHERE user_id=? AND read_at IS NULL", (me["id"],))
        conn.commit()
    return page
