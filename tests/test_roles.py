"""Role-based homepage, farmer / business-buyer auth and role guards. Run: python -m unittest tests.test_roles -v"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "roles.db")
config.UPLOAD_DIR = os.path.join(_tmp, "uploads")
config.OPENWEATHER_API_KEY = ""
config.DATA_GOV_API_KEY = ""

import app as app_module  # noqa: E402
import db  # noqa: E402

F = {"name": "Ramesh", "email": "ramesh@example.com", "phone": "9876543210", "password": "secret12", "confirm_password": "secret12"}
B = {"business_name": "Fresh Mart", "name": "Anita", "email": "anita@example.com", "phone": "9123456780", "business_type": "Supermarket",
     "business_location": "Kolar", "password": "secret12", "confirm_password": "secret12"}


class Roles(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        app_module.app.config["TESTING"] = True
        self.c = app_module.app.test_client()

    def users(self, email):
        return db.sqlite3.connect(config.DATABASE).execute(
            "SELECT role, phone, business_name, business_type, district, password_hash FROM users WHERE email=?", (email,)).fetchone()

    def test_welcome_page(self):
        t = self.c.get("/").get_data(as_text=True)
        for s in ["Farm Assistant", "Empowering Farmers. Connecting Businesses. Growing Together.", "I&#39;m a Farmer", "I&#39;m a Business Buyer",
                  "Farmer Login / Register", "Business Login / Register", "Manage your crops", "Discover fresh agricultural produce"]:
            self.assertIn(s, t.replace("I'm", "I&#39;m"))

    def test_auth_pages_load(self):
        for p in ["/farmer", "/buyer", "/farmer?tab=register", "/login", "/register", "/home"]:
            self.assertEqual(self.c.get(p).status_code, 200, p)

    def test_farmer_register_and_dashboard(self):
        r = self.c.post("/farmer/register", data=F)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.headers["Location"].endswith("/home"))
        row = self.users(F["email"])
        self.assertEqual(row[0], "farmer")
        self.assertNotIn("secret12", row[5])
        self.assertEqual(self.c.get("/home").status_code, 200)

    def test_buyer_register_and_dashboard(self):
        r = self.c.post("/buyer/register", data=B)
        self.assertEqual(r.status_code, 302)
        self.assertIn("/farmconnect/dashboard/buyer", r.headers["Location"])
        row = self.users(B["email"])
        self.assertEqual((row[0], row[2], row[3], row[4]), ("buyer", "Fresh Mart", "Supermarket", "Kolar"))
        self.assertEqual(self.c.get("/farmconnect/dashboard/buyer").status_code, 200)

    def test_validation_and_duplicates(self):
        bad = dict(F, confirm_password="different")
        self.assertEqual(self.c.post("/farmer/register", data=bad).status_code, 400)
        self.assertEqual(self.c.post("/farmer/register", data=dict(F, email="nope")).status_code, 400)
        self.assertEqual(self.c.post("/farmer/register", data=dict(F, phone="123")).status_code, 400)
        self.assertEqual(self.c.post("/farmer/register", data=dict(F, password="123", confirm_password="123")).status_code, 400)
        self.assertEqual(self.c.post("/buyer/register", data=dict(B, business_type="Bank")).status_code, 400)
        self.assertEqual(self.c.post("/buyer/register", data=dict(B, business_location="Mars")).status_code, 400)
        self.assertIsNone(self.users(F["email"]))
        self.c.post("/farmer/register", data=F)
        self.c.get("/logout")
        r = self.c.post("/buyer/register", data=dict(B, email=F["email"].upper()))
        self.assertEqual(r.status_code, 400)
        self.assertIn("already exists", r.get_data(as_text=True))

    def test_login_enforces_role(self):
        self.c.post("/farmer/register", data=F); self.c.get("/logout")
        self.c.post("/buyer/register", data=B); self.c.get("/logout")
        r = self.c.post("/buyer/login", data={"email": F["email"], "password": "secret12"})
        self.assertEqual(r.status_code, 403)
        self.assertIn("registered as a Farmer", r.get_data(as_text=True))
        r = self.c.post("/farmer/login", data={"email": B["email"], "password": "secret12"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.c.post("/farmer/login", data={"email": F["email"], "password": "bad"}).status_code, 401)
        r = self.c.post("/farmer/login", data={"email": F["email"].upper(), "password": "secret12"})
        self.assertTrue(r.headers["Location"].endswith("/home"))
        self.c.get("/logout")
        r = self.c.post("/buyer/login", data={"email": B["email"], "password": "secret12"})
        self.assertIn("/farmconnect/dashboard/buyer", r.headers["Location"])

    def test_buyer_blocked_from_farmer_pages(self):
        self.c.post("/buyer/register", data=B)
        for p in ["/home", "/expenses", "/disease", "/crop"]:
            r = self.c.get(p)
            self.assertEqual(r.status_code, 302, p)
            self.assertIn("/farmconnect/dashboard/buyer", r.headers["Location"])
        self.assertEqual(self.c.post("/api/crop", json={}).status_code, 403)
        self.assertEqual(self.c.get("/api/expenses").status_code, 403)

    def test_farmer_blocked_from_buyer_pages(self):
        self.c.post("/farmer/register", data=F)
        self.assertEqual(self.c.get("/farmconnect/dashboard/buyer").status_code, 403)
        self.assertEqual(self.c.get("/farmconnect/dashboard/farmer").status_code, 200)
        self.assertEqual(self.c.get("/crop").status_code, 200)

    def test_logout_returns_home_and_switch_role(self):
        self.c.post("/farmer/register", data=F)
        r = self.c.get("/logout", follow_redirects=True)
        self.assertIn("Business Login / Register", r.get_data(as_text=True))
        self.assertEqual(self.c.post("/buyer/register", data=B).status_code, 302)

    def test_existing_account_and_generic_login_still_work(self):
        self.c.post("/register", data={"name": "Old", "email": "old@example.com", "password": "secret12"}); self.c.get("/logout")
        r = self.c.post("/farmer/login", data={"email": "old@example.com", "password": "secret12"})
        self.assertTrue(r.headers["Location"].endswith("/home"))
        self.c.get("/logout")
        r = self.c.post("/login", data={"email": "old@example.com", "password": "secret12"})
        self.assertTrue(r.headers["Location"].endswith("/home"))

    def test_next_param_safety(self):
        self.c.post("/farmer/register", data=F); self.c.get("/logout")
        r = self.c.post("/farmer/login?next=//evil.example", data={"email": F["email"], "password": "secret12"})
        self.assertTrue(r.headers["Location"].endswith("/home"))
        self.c.get("/logout")
        r = self.c.post("/farmer/login?next=/expenses", data={"email": F["email"], "password": "secret12"})
        self.assertTrue(r.headers["Location"].endswith("/expenses"))


if __name__ == "__main__":
    unittest.main()


class Health(unittest.TestCase):
    def test_healthz(self):
        db.init_db()
        r = app_module.app.test_client().get("/healthz")
        self.assertEqual((r.status_code, r.get_json()["database"]), (200, "ok"))


class LandingRoleAware(unittest.TestCase):
    def test_logged_in_users_do_not_see_join_buttons(self):
        db.init_db()
        c = app_module.app.test_client()
        c.post("/farmer/register", data=dict(F, email="land@example.com"))
        t = c.get("/farmconnect/").get_data(as_text=True)
        self.assertNotIn("Register as a Business Buyer", t)
        self.assertIn("List a Product", t)
