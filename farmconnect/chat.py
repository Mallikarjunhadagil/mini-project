"""In-app messaging. Every message is saved in the database through a normal request; Socket.IO (when installed)
only pushes a 'new message' signal, and the page also polls, so nothing depends on websockets working."""
from datetime import datetime

from flask import abort, flash, jsonify, redirect, render_template, request, url_for

import db
from .bp import bp
from .realtime import push
from .utils import add_message, clean, current_user, get_conversation, login_required, to_float
from .orders import _load_request


def _conversation(cid):
    me = current_user()
    c = db.get_db().execute(
        """SELECT c.*, f.name AS farmer_name, f.verified AS farmer_verified, f.business_name AS farm_name,
                  b.name AS buyer_name, b.verified AS buyer_verified, b.business_name AS business_name,
                  b.business_type AS business_type, p.name AS product_name, p.price AS product_price, p.status AS product_status
           FROM fc_conversations c JOIN users f ON f.id=c.farmer_id JOIN users b ON b.id=c.buyer_id
           LEFT JOIN fc_products p ON p.id=c.product_id WHERE c.id=?""", (cid,)).fetchone()
    if not c:
        abort(404)
    if me["id"] not in (c["farmer_id"], c["buyer_id"]):
        abort(403)
    return c


def _serialize(m, me_id, names):
    created = (m["created_at"] or "").replace(" ", "T") + "Z"       # SQLite stores UTC
    return {"id": m["id"], "mine": m["sender_id"] == me_id, "system": m["sender_id"] is None,
            "sender": names.get(m["sender_id"], ""), "kind": m["kind"], "body": m["body"],
            "price": m["price"], "quantity": m["quantity"], "at": created}


def _fetch(conn, c, me, after=0, mark_read=True):
    rows = conn.execute("SELECT * FROM fc_messages WHERE conversation_id=? AND id>? ORDER BY id LIMIT 200", (c["id"], after)).fetchall()
    if mark_read:
        conn.execute("""UPDATE fc_messages SET read_at=datetime('now') WHERE conversation_id=? AND read_at IS NULL
                        AND (sender_id IS NULL OR sender_id != ?)""", (c["id"], me["id"]))
        conn.commit()
    names = {c["farmer_id"]: c["farmer_name"], c["buyer_id"]: c["business_name"] or c["buyer_name"]}
    return [_serialize(m, me["id"], names) for m in rows]


@bp.route("/messages")
@login_required
def messages():
    return _render_messages(None)


@bp.route("/messages/<int:cid>")
@login_required
def thread(cid):
    return _render_messages(cid)


def _render_messages(cid):
    me, conn = current_user(), db.get_db()
    col = "farmer_id" if me["role"] == "farmer" else "buyer_id"
    convs = conn.execute(
        f"""SELECT c.id, c.last_message_at, o.name AS other_name, o.business_name AS other_biz, o.verified AS other_verified,
                   p.name AS product_name,
                   (SELECT body FROM fc_messages WHERE conversation_id=c.id ORDER BY id DESC LIMIT 1) AS last_body,
                   (SELECT COUNT(*) FROM fc_messages WHERE conversation_id=c.id AND read_at IS NULL
                        AND (sender_id IS NULL OR sender_id != ?)) AS unread
            FROM fc_conversations c
            JOIN users o ON o.id = CASE WHEN c.farmer_id = ? THEN c.buyer_id ELSE c.farmer_id END
            LEFT JOIN fc_products p ON p.id = c.product_id
            WHERE c.{col} = ? ORDER BY c.last_message_at DESC""", (me["id"],) * 3).fetchall()
    active, initial = None, []
    if cid:
        active = _conversation(cid)
        initial = _fetch(conn, active, me)
        convs = [dict(r, unread=0) if r["id"] == cid else r for r in convs]
    return render_template("farmconnect/messages.html", fc_active="messages", convs=convs, active=active, initial=initial,
                           am_farmer=bool(active and me["id"] == active["farmer_id"]))


@bp.route("/messages/start", methods=["POST"])
@login_required
def start_chat():
    """A buyer opens a chat about a product."""
    me, conn = current_user(), db.get_db()
    if me["role"] != "buyer":
        abort(403)
    p = conn.execute("SELECT * FROM fc_products WHERE id=? AND status='active'", (request.form.get("product_id", type=int),)).fetchone()
    if not p:
        abort(404)
    c = get_conversation(conn, p["farmer_id"], me["id"], p["id"])
    conn.commit()
    return redirect(url_for("fc.thread", cid=c["id"]))


@bp.route("/requests/<int:rid>/chat")
@login_required
def request_chat(rid):
    r = _load_request(rid)
    conn = db.get_db()
    c = get_conversation(conn, r["farmer_id"], r["buyer_id"], r["product_id"])
    conn.commit()
    return redirect(url_for("fc.thread", cid=c["id"]))


@bp.route("/api/messages/<int:cid>", methods=["GET", "POST"])
@login_required
def api_messages(cid):
    me, conn = current_user(), db.get_db()
    c = _conversation(cid)
    if request.method == "GET":
        after = request.args.get("after", 0, type=int)
        return jsonify(messages=_fetch(conn, c, me, after))
    data = request.get_json(silent=True) or request.form
    kind = data.get("kind", "text")
    body = clean(data.get("body"), 1000)
    price = to_float(data.get("price")) if kind == "offer" else None
    qty = to_float(data.get("quantity")) if kind == "offer" else None
    if kind not in ("text", "offer"):
        return jsonify(error="Unknown message type."), 400
    if kind == "offer":
        if price is None or price <= 0:
            return jsonify(error="Enter the price per kg you propose."), 400
        if qty is not None and qty <= 0:
            return jsonify(error="Quantity must be above 0."), 400
        body = body or "Price proposal"
    elif not body:
        return jsonify(error="Type a message first."), 400
    mid = add_message(conn, cid, me["id"], body, kind, price, qty)
    other = c["buyer_id"] if me["id"] == c["farmer_id"] else c["farmer_id"]
    conn.commit()
    names = {c["farmer_id"]: c["farmer_name"], c["buyer_id"]: c["business_name"] or c["buyer_name"]}
    m = conn.execute("SELECT * FROM fc_messages WHERE id=?", (mid,)).fetchone()
    push(other, "message", {"conversation_id": cid, "message": _serialize(m, other, names)})
    return jsonify(message=_serialize(m, me["id"], names)), 201


@bp.route("/api/unread")
@login_required
def api_unread():
    me, conn = current_user(), db.get_db()
    return jsonify(unread_messages=unread_messages(conn, me["id"]), unread_notifications=unread_notifications(conn, me["id"]))


def unread_messages(conn, uid):
    return conn.execute(
        """SELECT COUNT(*) FROM fc_messages m JOIN fc_conversations c ON c.id = m.conversation_id
           WHERE (c.farmer_id = ? OR c.buyer_id = ?) AND m.read_at IS NULL AND (m.sender_id IS NULL OR m.sender_id != ?)""",
        (uid, uid, uid)).fetchone()[0]


def unread_notifications(conn, uid):
    return conn.execute("SELECT COUNT(*) FROM fc_notifications WHERE user_id=? AND read_at IS NULL", (uid,)).fetchone()[0]
