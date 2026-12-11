"""Administrator tools: verify people and handle reports. Admins are the e-mail addresses listed in ADMIN_EMAILS (.env).
A 'verified' badge is shown only after an administrator has pressed Verify here."""
from flask import abort, flash, redirect, render_template, request, url_for

import db
from .bp import bp
from .utils import admin_required, current_user, notify


@bp.route("/admin")
@admin_required
def admin():
    conn = db.get_db()
    q = (request.args.get("q") or "").strip()
    users = conn.execute(
        """SELECT id, name, email, role, district, business_name, business_type, verified, created_at FROM users
           WHERE (? = '' OR name LIKE '%'||?||'%' OR email LIKE '%'||?||'%' OR business_name LIKE '%'||?||'%')
           ORDER BY verified, id DESC LIMIT 100""", (q, q, q, q)).fetchall()
    reports = conn.execute(
        """SELECT r.*, p.name AS product_name, p.status AS product_status, u.name AS reporter, f.name AS farmer_name
           FROM fc_reports r LEFT JOIN fc_products p ON p.id=r.product_id JOIN users u ON u.id=r.reporter_id
           LEFT JOIN users f ON f.id=p.farmer_id ORDER BY (r.status='open') DESC, r.id DESC LIMIT 100""").fetchall()
    return render_template("farmconnect/admin.html", fc_active="", users=users, reports=reports, q=q)


@bp.route("/admin/verify/<int:uid>", methods=["POST"])
@admin_required
def admin_verify(uid):
    conn = db.get_db()
    u = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not u:
        abort(404)
    new = 0 if u["verified"] else 1
    conn.execute("UPDATE users SET verified=?, verified_at=CASE WHEN ?=1 THEN datetime('now') ELSE NULL END WHERE id=?", (new, new, uid))
    if new:
        notify(conn, uid, "Your Farm Connect profile has been verified by an administrator.", url_for("fc.dashboard"))
    conn.commit()
    flash(f"{u['name']} is now {'verified' if new else 'not verified'}.", "success")
    return redirect(request.referrer or url_for("fc.admin"))


@bp.route("/admin/reports/<int:rid>/resolve", methods=["POST"])
@admin_required
def admin_report_resolve(rid):
    conn = db.get_db()
    conn.execute("UPDATE fc_reports SET status='resolved' WHERE id=?", (rid,))
    conn.commit()
    flash("Report marked as resolved.", "success")
    return redirect(url_for("fc.admin"))


@bp.route("/admin/product/<int:pid>/pause", methods=["POST"])
@admin_required
def admin_product_pause(pid):
    conn = db.get_db()
    conn.execute("UPDATE fc_products SET status='paused' WHERE id=?", (pid,))
    conn.commit()
    flash("Listing paused.", "success")
    return redirect(url_for("fc.admin"))
