"""Account security: verify email / phone with a one-time password (OTP), alert preferences, forgot-password."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash

import db
import security
from farmconnect.utils import EMAIL_RE, current_user, login_required
from services import messaging, otp

acct = Blueprint("acct", __name__)


def _mask_email(e):
    name, _, dom = e.partition("@")
    return name[:2] + "***@" + dom


def _mask_phone(p):
    return "******" + p[-4:] if len(p) >= 4 else p


@acct.route("/account")
@login_required
def account_page():
    me = current_user()
    row = db.get_db().execute("SELECT email, phone, email_verified, phone_verified, alert_email, alert_sms FROM users WHERE id=?", (me["id"],)).fetchone()
    log = db.get_db().execute("SELECT event, ip, created_at FROM security_log WHERE user_id=? ORDER BY id DESC LIMIT 6", (me["id"],)).fetchall()
    return render_template("account.html", active="", u=row, email_masked=_mask_email(row["email"]),
                           phone_masked=_mask_phone(row["phone"]) if row["phone"] else "", log=log,
                           email_ok=messaging.email_configured(), sms_ok=messaging.sms_configured(),
                           pending=session.get("otp_pending"))


@acct.route("/account/otp/send", methods=["POST"])
@login_required
def otp_send():
    me, conn = current_user(), db.get_db()
    channel = request.form.get("channel")
    row = conn.execute("SELECT email, phone FROM users WHERE id=?", (me["id"],)).fetchone()
    if channel not in ("email", "phone") or security.too_many("otpsend:" + str(me["id"]), 10, 3600):
        flash("Too many requests. Please try again later.", "danger")
        return redirect(url_for("acct.account_page"))
    target = row["email"] if channel == "email" else row["phone"]
    if not target:
        flash("Add your phone number first (Farm Connect > Profile).", "warning")
        return redirect(url_for("acct.account_page"))
    ok, msg = otp.issue(conn, me["id"], "verify_" + channel, "email" if channel == "email" else "sms", target)
    if ok:
        session["otp_pending"] = channel
        security.audit("otp_sent", me["id"], channel)
        flash(f"A 6-digit code was sent to {_mask_email(target) if channel == 'email' else _mask_phone(target)}.", "success")
    else:
        flash(msg, "warning")
    return redirect(url_for("acct.account_page"))


@acct.route("/account/otp/verify", methods=["POST"])
@login_required
def otp_verify():
    me, conn = current_user(), db.get_db()
    channel = request.form.get("channel")
    if channel not in ("email", "phone"):
        return redirect(url_for("acct.account_page"))
    row = conn.execute("SELECT email, phone FROM users WHERE id=?", (me["id"],)).fetchone()
    target = row["email"] if channel == "email" else row["phone"]
    if otp.verify(conn, me["id"], "verify_" + channel, request.form.get("code", ""), target):
        conn.execute(f"UPDATE users SET {channel}_verified=1 WHERE id=?", (me["id"],))
        conn.commit()
        session.pop("otp_pending", None)
        security.audit("verified_" + channel, me["id"])
        flash(f"Your {channel} is verified.", "success")
    else:
        security.audit("otp_failed", me["id"], channel)
        flash("That code is wrong or has expired. Ask for a new one.", "danger")
    return redirect(url_for("acct.account_page"))


@acct.route("/account/prefs", methods=["POST"])
@login_required
def prefs():
    me, conn = current_user(), db.get_db()
    row = conn.execute("SELECT email_verified, phone_verified FROM users WHERE id=?", (me["id"],)).fetchone()
    want_email, want_sms = bool(request.form.get("alert_email")), bool(request.form.get("alert_sms"))
    if (want_email and not row["email_verified"]) or (want_sms and not row["phone_verified"]):
        flash("Verify your email / phone with a code first; alerts are sent only to verified contacts.", "warning")
    else:
        conn.execute("UPDATE users SET alert_email=?, alert_sms=? WHERE id=?", (int(want_email), int(want_sms), me["id"]))
        conn.commit()
        flash("Alert settings saved.", "success")
    return redirect(url_for("acct.account_page"))


# ------------------------------------------------------------------ forgot password (email OTP)
@acct.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        if security.too_many("forgot:" + security.client_ip(), 10, 3600):
            flash("Too many requests. Please try again later.", "danger")
            return render_template("forgot.html", active="", step="ask"), 429
        if not messaging.email_configured():
            flash("Password reset by email is not set up on this server yet. Please contact the administrator.", "warning")
            return render_template("forgot.html", active="", step="ask")
        conn = db.get_db()
        u = conn.execute("SELECT id, email FROM users WHERE email=?", (email,)).fetchone() if EMAIL_RE.match(email) else None
        if u:
            otp.issue(conn, u["id"], "reset_password", "email", u["email"])
            security.audit("reset_requested", u["id"])
        flash("If that email is registered, a 6-digit code has been sent to it.", "info")      # same answer either way
        return render_template("forgot.html", active="", step="reset", email=email)
    return render_template("forgot.html", active="", step="ask")


@acct.route("/forgot/reset", methods=["POST"])
def forgot_reset():
    email = request.form.get("email", "").strip().lower()
    code, pw, pw2 = request.form.get("code", ""), request.form.get("password", ""), request.form.get("confirm_password", "")
    if security.too_many("reset:" + email, 8, 900) or security.too_many("resetip:" + security.client_ip(), 20, 900):
        flash("Too many attempts. Please wait and try again.", "danger")
        return render_template("forgot.html", active="", step="reset", email=email), 429
    problem = security.password_problem(pw) or (None if pw == pw2 else "The two passwords do not match.")
    if problem:
        flash(problem, "danger")
        return render_template("forgot.html", active="", step="reset", email=email), 400
    conn = db.get_db()
    u = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if not u or not otp.verify(conn, u["id"], "reset_password", code):
        flash("That code is wrong or has expired.", "danger")
        return render_template("forgot.html", active="", step="reset", email=email), 400
    conn.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(pw), u["id"]))
    conn.commit()
    security.audit("password_reset", u["id"])
    session.clear()
    flash("Your password was changed. Please log in.", "success")
    return redirect(url_for("welcome"))
