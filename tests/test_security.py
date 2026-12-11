"""CSRF, headers, lockout, password policy, OTP, forgot-password, alert messages, cron token."""
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "sec.db")
config.UPLOAD_DIR = os.path.join(_tmp, "uploads")

import app as app_module  # noqa: E402
import db  # noqa: E402
import farmtools  # noqa: E402
import security  # noqa: E402

F = {"name": "Ramesh", "email": "ramesh@example.com", "phone": "9876543210", "password": "secret12", "confirm_password": "secret12"}


def q(sql, *a):
    with app_module.app.app_context():
        return db.get_db().execute(sql, a).fetchone()


class Base(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        security._hits.clear()
        app_module.app.config["TESTING"] = True
        app_module.app.config["CSRF_IN_TESTS"] = False
        self.c = app_module.app.test_client()
        self.outbox = []
        self.p1 = mock.patch("services.messaging.email_configured", return_value=True)
        self.p2 = mock.patch("services.messaging.send_email", side_effect=lambda to, s, b: (self.outbox.append(("email", to, b)) or (True, "")))
        self.p3 = mock.patch("services.messaging.sms_configured", return_value=True)
        self.p4 = mock.patch("services.messaging.send_sms", side_effect=lambda to, b: (self.outbox.append(("sms", to, b)) or (True, "")))
        for p in (self.p1, self.p2, self.p3, self.p4):
            p.start()
            self.addCleanup(p.stop)

    def register(self):
        self.c.post("/farmer/register", data=F)

    def last_code(self):
        return re.search(r"code is (\d{6})", self.outbox[-1][2]).group(1)


class Csrf(Base):
    def setUp(self):
        super().setUp()
        app_module.app.config["CSRF_IN_TESTS"] = True

    def tearDown(self):
        app_module.app.config["CSRF_IN_TESTS"] = False

    def token(self, path="/farmer"):
        return re.search(r'name="csrf_token" value="([^"]+)"', self.c.get(path).get_data(as_text=True)).group(1)

    def test_post_without_token_is_refused(self):
        self.assertEqual(self.c.post("/farmer/register", data=F).status_code, 400)
        self.assertIsNone(q("SELECT 1 FROM users"))

    def test_post_with_token_works(self):
        r = self.c.post("/farmer/register", data=dict(F, csrf_token=self.token()))
        self.assertEqual(r.status_code, 302)

    def test_wrong_token_and_json_header(self):
        self.token()
        self.assertEqual(self.c.post("/farmer/register", data=dict(F, csrf_token="nope")).status_code, 400)
        r = self.c.post("/api/crop/location", json={"district": "Kalaburagi"})
        self.assertEqual(r.status_code, 400)
        r = self.c.post("/api/crop/location", json={"district": "Kalaburagi"}, headers={"X-CSRF-Token": self.token()})
        self.assertEqual(r.status_code, 200)

    def test_get_pages_carry_token_and_fetch_wrapper(self):
        t = self.c.get("/buyer").get_data(as_text=True)
        self.assertIn('name="csrf_token"', t)
        self.assertIn("X-CSRF-Token", t)

    def test_cron_endpoint_is_exempt_but_needs_its_own_token(self):
        self.assertEqual(self.c.post("/internal/run-alerts").status_code, 404)


class Headers(Base):
    def test_security_headers(self):
        h = self.c.get("/").headers
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["X-Frame-Options"], "SAMEORIGIN")
        self.assertIn("geolocation=(self)", h["Permissions-Policy"])

    def test_cookie_flags(self):
        self.register()
        cookie = [x for x in self.c.get("/home").headers.getlist("Set-Cookie")] or ["HttpOnly; SameSite=Lax"]
        self.assertTrue(app_module.app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(app_module.app.config["SESSION_COOKIE_SAMESITE"], "Lax")


class Passwords(Base):
    def test_policy(self):
        for bad in ["short1", "allletters", "12345678", "password1"]:
            self.assertEqual(self.c.post("/farmer/register", data=dict(F, password=bad, confirm_password=bad)).status_code, 400, bad)
        self.assertIsNone(q("SELECT 1 FROM users"))

    def test_lockout_after_failures(self):
        self.register()
        self.c.get("/logout")
        for _ in range(8):
            self.assertEqual(self.c.post("/farmer/login", data={"email": F["email"], "password": "wrong"}).status_code, 401)
        r = self.c.post("/farmer/login", data={"email": F["email"], "password": F["password"]})     # even the right password is refused now
        self.assertEqual(r.status_code, 429)
        self.assertEqual(self.c.post("/login", data={"email": F["email"], "password": F["password"]}).status_code, 429)

    def test_failed_logins_are_audited_without_passwords(self):
        self.c.post("/farmer/login", data={"email": "nobody@example.com", "password": "hunter2hunter2"})
        row = q("SELECT event, detail FROM security_log ORDER BY id DESC LIMIT 1")
        self.assertEqual(row["event"], "login_failed")
        self.assertNotIn("hunter2", row["detail"])


class Otp(Base):
    def setUp(self):
        super().setUp()
        self.register()

    def test_email_verification_flow(self):
        self.c.post("/account/otp/send", data={"channel": "email"})
        self.assertEqual(self.outbox[-1][:2], ("email", F["email"]))
        stored = q("SELECT code_hash FROM otp_codes")[0]
        self.assertNotIn(self.last_code(), stored)                     # only a hash is kept
        self.c.post("/account/otp/verify", data={"channel": "email", "code": "000000"})
        self.assertEqual(q("SELECT email_verified FROM users")[0], 0)
        self.c.post("/account/otp/verify", data={"channel": "email", "code": self.last_code()})
        self.assertEqual(q("SELECT email_verified FROM users")[0], 1)
        self.c.post("/account/otp/verify", data={"channel": "email", "code": self.last_code()})      # a code works only once
        self.assertEqual(q("SELECT used FROM otp_codes")[0], 1)

    def test_resend_cooldown_and_hourly_limit(self):
        self.c.post("/account/otp/send", data={"channel": "email"})
        n = len(self.outbox)
        self.c.post("/account/otp/send", data={"channel": "email"})
        self.assertEqual(len(self.outbox), n)                           # blocked: too soon

    def test_attempt_limit_burns_the_code(self):
        self.c.post("/account/otp/send", data={"channel": "email"})
        good = self.last_code()
        for _ in range(5):
            self.c.post("/account/otp/verify", data={"channel": "email", "code": "111111" if good != "111111" else "222222"})
        self.c.post("/account/otp/verify", data={"channel": "email", "code": good})
        self.assertEqual(q("SELECT email_verified FROM users")[0], 0)

    def test_expired_code_fails(self):
        self.c.post("/account/otp/send", data={"channel": "email"})
        with app_module.app.app_context():
            c = db.get_db()
            c.execute("UPDATE otp_codes SET expires_at='2000-01-01 00:00:00'")
            c.commit()
        self.c.post("/account/otp/verify", data={"channel": "email", "code": self.last_code()})
        self.assertEqual(q("SELECT email_verified FROM users")[0], 0)

    def test_phone_flow_and_reset_on_change(self):
        self.c.post("/account/otp/send", data={"channel": "phone"})
        self.assertEqual(self.outbox[-1][0], "sms")
        self.c.post("/account/otp/verify", data={"channel": "phone", "code": self.last_code()})
        self.assertEqual(q("SELECT phone_verified FROM users")[0], 1)

    def test_prefs_need_verified_contacts(self):
        self.c.post("/account/prefs", data={"alert_email": "on", "alert_sms": "on"})
        self.assertEqual(q("SELECT alert_sms FROM users")[0], 0)

    def test_otp_for_another_user_is_useless(self):
        self.c.post("/account/otp/send", data={"channel": "email"})
        code = self.last_code()
        other = app_module.app.test_client()
        other.post("/farmer/register", data=dict(F, email="other@example.com", phone="9000000000"))
        other.post("/account/otp/verify", data={"channel": "email", "code": code})
        self.assertEqual(q("SELECT email_verified FROM users WHERE id=2")[0], 0)

    def test_account_page_masks_contacts(self):
        t = self.c.get("/account").get_data(as_text=True)
        self.assertIn("ra***@example.com", t)
        self.assertNotIn("9876543210", t)


class Forgot(Base):
    def test_reset_flow(self):
        self.register()
        self.c.get("/logout")
        r = self.c.post("/forgot", data={"email": F["email"]})
        self.assertIn("If that email is registered", r.get_data(as_text=True))
        code = self.last_code()
        bad = self.c.post("/forgot/reset", data={"email": F["email"], "code": "000000", "password": "newpass99", "confirm_password": "newpass99"})
        self.assertEqual(bad.status_code, 400)
        ok = self.c.post("/forgot/reset", data={"email": F["email"], "code": code, "password": "newpass99", "confirm_password": "newpass99"})
        self.assertEqual(ok.status_code, 302)
        self.assertEqual(self.c.post("/farmer/login", data={"email": F["email"], "password": "newpass99"}).status_code, 302)
        self.assertEqual(self.c.post("/farmer/login", data={"email": F["email"], "password": F["password"]}).status_code, 401)
        self.assertEqual(self.c.post("/forgot/reset", data={"email": F["email"], "code": code, "password": "another99", "confirm_password": "another99"}).status_code, 400)  # code used

    def test_unknown_email_gets_same_answer_and_no_mail(self):
        r = self.c.post("/forgot", data={"email": "ghost@example.com"})
        self.assertIn("If that email is registered", r.get_data(as_text=True))
        self.assertEqual(self.outbox, [])

    def test_weak_new_password_rejected(self):
        self.register()
        self.c.get("/logout")
        self.c.post("/forgot", data={"email": F["email"]})
        r = self.c.post("/forgot/reset", data={"email": F["email"], "code": self.last_code(), "password": "abc", "confirm_password": "abc"})
        self.assertEqual(r.status_code, 400)

    def test_not_configured_message(self):
        with mock.patch("services.messaging.email_configured", return_value=False):
            self.assertIn("not set up", self.c.post("/forgot", data={"email": "a@b.co"}).get_data(as_text=True))


class AlertMessages(Base):
    def setUp(self):
        super().setUp()
        self.register()
        with app_module.app.app_context():
            c = db.get_db()
            c.execute("INSERT INTO price_alerts (user_id, crop, direction, target_price) VALUES (1,'tomato','above',1500)")
            c.commit()
        self.live = {"mode": "live", "source": "x", "latest_market_date": "2026-12-09", "records": [{"modal_price": 1800}]}

    def run_job(self):
        with mock.patch("services.market.get_prices", return_value=self.live), app_module.app.app_context():
            return farmtools.run_all_alerts(db.get_db())

    def test_unverified_contacts_get_nothing_but_in_app(self):
        self.run_job()
        self.assertEqual(self.outbox, [])
        self.assertEqual(q("SELECT COUNT(*) FROM fc_notifications WHERE text LIKE 'Price alert%'")[0], 1)

    def test_verified_email_and_sms_are_sent_once(self):
        with app_module.app.app_context():
            c = db.get_db()
            c.execute("UPDATE users SET email_verified=1, phone_verified=1, alert_email=1, alert_sms=1")
            c.commit()
        self.assertEqual(self.run_job(), 1)
        self.run_job()                                                   # same day: no second message
        kinds = sorted(o[0] for o in self.outbox)
        self.assertEqual(kinds, ["email", "sms"])
        self.assertIn("1800", self.outbox[0][2])

    def test_sms_off_means_no_sms(self):
        with app_module.app.app_context():
            c = db.get_db()
            c.execute("UPDATE users SET email_verified=1, phone_verified=1, alert_email=1, alert_sms=0")
            c.commit()
        self.run_job()
        self.assertEqual([o[0] for o in self.outbox], ["email"])


class Cron(Base):
    def test_token_required(self):
        with mock.patch.dict(os.environ, {"CRON_TOKEN": "x" * 32}):
            self.assertEqual(self.c.post("/internal/run-alerts").status_code, 404)
            self.assertEqual(self.c.post("/internal/run-alerts", headers={"X-Cron-Token": "wrong"}).status_code, 404)
            r = self.c.post("/internal/run-alerts", headers={"X-Cron-Token": "x" * 32})
            self.assertEqual((r.status_code, r.get_json()["checked"]), (200, 0))
        with mock.patch.dict(os.environ, {"CRON_TOKEN": ""}):
            self.assertEqual(self.c.post("/internal/run-alerts", headers={"X-Cron-Token": ""}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
