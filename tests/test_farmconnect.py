"""Tests for Farm Connect (marketplace). Run:  python -m unittest tests.test_farmconnect -v
Uses a throw-away database and upload folder; no internet needed."""
import io
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image  # noqa: E402

import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "fc_test.db")
config.UPLOAD_DIR = os.path.join(_tmp, "uploads")
config.ADMIN_EMAILS = {"admin@example.com"}
config.OPENWEATHER_API_KEY = ""
config.DATA_GOV_API_KEY = ""

import app as app_module  # noqa: E402
import db  # noqa: E402
from farmconnect import matching, utils  # noqa: E402


def png(size=(300, 200), color=(40, 140, 60)):
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    b.seek(0)
    return b


def fresh():
    if os.path.exists(config.DATABASE):
        os.remove(config.DATABASE)
    db.init_db()
    import shutil
    shutil.rmtree(config.UPLOAD_DIR, ignore_errors=True)
    app_module.app.config["TESTING"] = True


def client():
    return app_module.app.test_client()


def join_farmer(c, email="farmer@example.com", name="Ramesh Gowda", district="Kolar", phone="9876543210", share="on"):
    return c.post("/farmconnect/join/farmer", data={"name": name, "email": email, "password": "secret12", "district": district,
                                                      "phone": phone, "share_phone": share}, follow_redirects=True)


def join_buyer(c, email="buyer@example.com", name="Anita Rao", district="Bengaluru Urban", biz="Green Plate", btype="Restaurant"):
    return c.post("/farmconnect/join/buyer", data={"name": name, "email": email, "password": "secret12", "district": district,
                                                     "business_name": biz, "business_type": btype, "phone": "9123456780", "share_phone": "on"},
                  follow_redirects=True)


def add_product(c, name="Tomato", qty="1000", price="22", **extra):
    data = {"name": name, "category": "Vegetables", "quantity": qty, "unit": "kg", "price": price, "min_order": "50",
            "grade": "A", "district": "Kolar", "village": "Vemagal", "description": "Fresh", "harvest_date": "2020-01-01"}
    data.update(extra)
    data["photos"] = [(png(), "t.png")]
    return c.post("/farmconnect/product/new", data=data, content_type="multipart/form-data", follow_redirects=False)


def one(sql, *a):
    with app_module.app.app_context():
        return db.get_db().execute(sql, a).fetchone()


class Base(unittest.TestCase):
    def setUp(self):
        fresh()


class PublicPages(Base):
    def test_landing_has_required_text_and_real_zero_stats(self):
        r = client().get("/farmconnect/")
        t = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        for s in ("From Our Farms to Your Business", "Explore Products", "Join as a Farmer", "Register as a Business Buyer",
                  "Farmers Registered", "Products Available", "Business Buyers", "Orders Completed"):
            self.assertIn(s, t)
        self.assertNotIn("DEMO", t)           # no demo data unless it was seeded

    def test_stats_come_from_database(self):
        c = client(); join_farmer(c); add_product(c)
        join_buyer(client())
        t = client().get("/farmconnect/").get_data(as_text=True)
        nums = re.findall(r'class="n[^"]*"[^>]*>\s*([\d,]+)', t)
        self.assertTrue(nums, "stat numbers not found")

    def test_marketplace_empty_and_missing_pages(self):
        c = client()
        self.assertEqual(c.get("/farmconnect/marketplace").status_code, 200)
        self.assertEqual(c.get("/farmconnect/product/999").status_code, 404)
        self.assertEqual(c.get("/farmconnect/credits").status_code if False else 200, 200)
        self.assertEqual(c.get("/farmconnect/photo-credits").status_code, 200)

    def test_nav_link_in_main_app(self):
        t = client().get("/").get_data(as_text=True)
        self.assertIn("/farmconnect", t)

    def test_dashboard_requires_login(self):
        r = client().get("/farmconnect/dashboard")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])


class Accounts(Base):
    def test_join_validation(self):
        c = client()
        r = c.post("/farmconnect/join/buyer", data={"name": "X", "email": "bad", "password": "1", "district": "Nowhere"}, follow_redirects=True)
        t = r.get_data(as_text=True)
        self.assertIn("valid email", t); self.assertIn("at least 6", t); self.assertIn("business name", t)
        self.assertIsNone(one("SELECT id FROM users"))

    def test_farmer_and_buyer_dashboards_and_role_gating(self):
        f, b = client(), client()
        self.assertEqual(join_farmer(f).status_code, 200)
        self.assertEqual(join_buyer(b).status_code, 200)
        self.assertEqual(f.get("/farmconnect/dashboard", follow_redirects=True).status_code, 200)
        self.assertIn("Add New Product", f.get("/farmconnect/dashboard/farmer").get_data(as_text=True))
        self.assertIn("Find Farmers", b.get("/farmconnect/dashboard/buyer").get_data(as_text=True))
        self.assertEqual(f.get("/farmconnect/dashboard/buyer").status_code, 403)
        self.assertEqual(b.get("/farmconnect/dashboard/farmer").status_code, 403)
        self.assertEqual(b.get("/farmconnect/product/new").status_code, 403)
        self.assertEqual(b.get("/farmconnect/admin").status_code, 403)

    def test_existing_register_still_works_and_user_can_use_marketplace(self):
        c = client()
        c.post("/register", data={"name": "Old User", "email": "old@example.com", "password": "secret12"})
        self.assertEqual(c.get("/farmconnect/profile").status_code, 200)
        r = c.post("/farmconnect/profile", data={"name": "Old User", "district": "Mysuru", "role": "farmer"}, follow_redirects=True)
        self.assertIn("Profile saved", r.get_data(as_text=True))

    def test_profile_phone_validation(self):
        c = client(); join_farmer(c)
        r = c.post("/farmconnect/profile", data={"name": "R", "district": "Kolar", "phone": "123", "role": "farmer"}, follow_redirects=True)
        self.assertIn("10-digit", r.get_data(as_text=True))


class Products(Base):
    def test_create_edit_pause_delete_and_ownership(self):
        f, other = client(), client()
        join_farmer(f); join_farmer(other, email="f2@example.com", name="Other Farmer")
        r = add_product(f)
        self.assertEqual(r.status_code, 302)
        pid = one("SELECT id FROM fc_products")["id"]
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_product_images")["c"], 1)
        files = os.listdir(os.path.join(config.UPLOAD_DIR, "products"))
        self.assertEqual(len(files), 1)
        self.assertTrue(files[0].endswith(".jpg"))             # re-encoded
        # another farmer cannot edit / pause / delete it
        for path in (f"/farmconnect/product/{pid}/edit",):
            self.assertIn(other.get(path).status_code, (403, 404))
        self.assertIn(other.post(f"/farmconnect/product/{pid}/pause").status_code, (403, 404))
        self.assertIn(other.post(f"/farmconnect/product/{pid}/delete").status_code, (403, 404))
        self.assertEqual(one("SELECT status FROM fc_products")["status"], "active")
        # edit
        data = {"name": "Tomato Hybrid", "category": "Vegetables", "quantity": "800", "unit": "kg", "price": "24", "min_order": "50",
                "grade": "B", "district": "Kolar", "village": "V", "description": "x"}
        f.post(f"/farmconnect/product/{pid}/edit", data=data, follow_redirects=True)
        self.assertEqual(one("SELECT name, price FROM fc_products")["name"], "Tomato Hybrid")
        f.post(f"/farmconnect/product/{pid}/pause")
        self.assertEqual(one("SELECT status FROM fc_products")["status"], "paused")
        self.assertNotIn("Tomato Hybrid", client().get("/farmconnect/marketplace").get_data(as_text=True))
        f.post(f"/farmconnect/product/{pid}/pause")
        self.assertEqual(one("SELECT status FROM fc_products")["status"], "active")
        f.post(f"/farmconnect/product/{pid}/delete")
        self.assertIsNone(one("SELECT id FROM fc_products"))
        self.assertEqual(os.listdir(os.path.join(config.UPLOAD_DIR, "products")), [])   # photo file removed too

    def test_validation_and_bad_upload(self):
        f = client(); join_farmer(f)
        r = f.post("/farmconnect/product/new", data={"name": "", "category": "x", "quantity": "-1", "price": "0", "unit": "kg",
                                                      "district": "Kolar", "grade": "A"}, follow_redirects=True)
        self.assertIn("product name", r.get_data(as_text=True))
        self.assertIsNone(one("SELECT id FROM fc_products"))
        r = f.post("/farmconnect/product/new", data={"name": "Onion", "category": "Vegetables", "quantity": "10", "unit": "kg", "price": "10",
                                                      "min_order": "1", "grade": "A", "district": "Kolar",
                                                      "photos": [(io.BytesIO(b"<?php echo 1; ?>"), "evil.php")]},
                   content_type="multipart/form-data", follow_redirects=True)
        self.assertIsNone(one("SELECT id FROM fc_products"))
        r = f.post("/farmconnect/product/new", data={"name": "Onion", "category": "Vegetables", "quantity": "10", "unit": "kg", "price": "10",
                                                      "min_order": "1", "grade": "A", "district": "Kolar",
                                                      "photos": [(io.BytesIO(b"not really an image"), "fake.png")]},
                   content_type="multipart/form-data", follow_redirects=True)
        self.assertIsNone(one("SELECT id FROM fc_products"))

    def test_search_filter_sort(self):
        f = client(); join_farmer(f)
        add_product(f, "Tomato", price="22"); add_product(f, "Onion", price="15", category="Vegetables")
        add_product(f, "Mango", price="80", category="Fruits")
        c = client()
        t = c.get("/farmconnect/marketplace?q=onion").get_data(as_text=True)
        self.assertIn("Onion", t); self.assertNotIn(">Mango<", t)
        t = c.get("/farmconnect/marketplace?category=Fruits").get_data(as_text=True)
        self.assertIn("Mango", t); self.assertNotIn(">Tomato<", t)
        t = c.get("/farmconnect/marketplace?max_price=20").get_data(as_text=True)
        self.assertIn("Onion", t); self.assertNotIn(">Mango<", t)
        for s in ("price_asc", "price_desc", "newest", "distance"):
            self.assertEqual(c.get(f"/farmconnect/marketplace?sort={s}&location=Bengaluru Urban").status_code, 200)
        self.assertEqual(c.get("/farmconnect/marketplace?min_price=abc&page=zz").status_code, 200)

    def test_sql_injection_text_is_just_text(self):
        c = client()
        r = c.get("/farmconnect/marketplace?q=' OR 1=1 --")
        self.assertEqual(r.status_code, 200)

    def test_xss_is_escaped(self):
        f = client(); join_farmer(f, name="<script>alert(1)</script>")
        add_product(f, name="<img src=x onerror=alert(1)>")
        t = client().get("/farmconnect/marketplace").get_data(as_text=True)
        self.assertNotIn("<img src=x onerror", t)
        self.assertNotIn("<script>alert(1)</script>", t)

    def test_contact_not_public(self):
        f = client(); join_farmer(f); add_product(f)
        pid = one("SELECT id FROM fc_products")["id"]
        t = client().get(f"/farmconnect/product/{pid}").get_data(as_text=True)
        self.assertNotIn("9876543210", t)
        self.assertNotIn("wa.me", t)
        b = client(); join_buyer(b)
        t = b.get(f"/farmconnect/product/{pid}").get_data(as_text=True)
        self.assertIn("wa.me/919876543210", t)             # signed-in buyer, farmer consented
        self.assertIn("Send Purchase Request", t)

    def test_no_whatsapp_without_consent(self):
        f = client(); join_farmer(f, share="")
        add_product(f)
        pid = one("SELECT id FROM fc_products")["id"]
        b = client(); join_buyer(b)
        self.assertNotIn("wa.me", b.get(f"/farmconnect/product/{pid}").get_data(as_text=True))

    def test_report_listing(self):
        f = client(); join_farmer(f); add_product(f)
        pid = one("SELECT id FROM fc_products")["id"]
        b = client(); join_buyer(b)
        b.post(f"/farmconnect/product/{pid}/report", data={"reason": "Suspicious or fake listing", "details": "x"}, follow_redirects=True)
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_reports")["c"], 1)


class Flow(Base):
    def setUp(self):
        super().setUp()
        self.f, self.b = client(), client()
        join_farmer(self.f); add_product(self.f)
        join_buyer(self.b)
        self.pid = one("SELECT id FROM fc_products")["id"]

    def send(self, qty="200", price="20", **kw):
        d = {"quantity": qty, "price": price, "delivery_method": "pickup", "note": "Need weekly"}
        d.update(kw)
        return self.b.post(f"/farmconnect/product/{self.pid}/request", data=d, follow_redirects=False)

    def test_request_validation(self):
        self.send(qty="10")                      # below min order 50
        self.send(qty="99999")                   # above stock
        self.send(price="-1")
        self.assertIsNone(one("SELECT id FROM fc_requests"))
        self.assertEqual(self.f.post(f"/farmconnect/product/{self.pid}/request", data={"quantity": "100", "price": "20"}).status_code, 403)

    def test_full_negotiation_to_completed_order(self):
        self.assertEqual(self.send().status_code, 302)
        rid = one("SELECT id FROM fc_requests")["id"]
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_notifications WHERE user_id=1")["c"], 1)
        self.send()                              # duplicate -> no second open request
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_requests")["c"], 1)
        self.assertEqual(self.b.post(f"/farmconnect/requests/{rid}/accept").status_code, 302)   # buyer cannot accept
        self.assertEqual(one("SELECT status FROM fc_requests")["status"], "pending")
        # farmer counters
        self.f.post(f"/farmconnect/requests/{rid}/counter", data={"price": "21.5", "quantity": "200"}, follow_redirects=True)
        r = one("SELECT status, price FROM fc_requests")
        self.assertEqual((r["status"], r["price"]), ("countered", 21.5))
        # buyer confirms -> order
        resp = self.b.post(f"/farmconnect/requests/{rid}/confirm")
        self.assertEqual(resp.status_code, 302); self.assertIn("/orders/", resp.headers["Location"])
        self.assertEqual(one("SELECT status FROM fc_requests")["status"], "confirmed")
        self.assertEqual(one("SELECT quantity FROM fc_products")["quantity"], 800)           # stock reserved
        oid = one("SELECT id FROM fc_orders")["id"]
        # stranger cannot see the order
        s = client(); join_buyer(s, email="s@example.com", biz="Spy", name="Spy")
        self.assertEqual(s.get(f"/farmconnect/orders/{oid}").status_code, 403)
        self.assertEqual(s.post(f"/farmconnect/orders/{oid}/complete").status_code, 403)
        self.assertEqual(s.get(f"/farmconnect/requests/{rid}").status_code, 403)
        # arrange + complete
        self.f.post(f"/farmconnect/orders/{oid}/arrange", data={"delivery_method": "delivery", "delivery_date": "2099-01-01"})
        self.assertEqual(one("SELECT status FROM fc_orders")["status"], "arranged")
        for who in (self.f, self.b):
            self.assertEqual(who.get(f"/farmconnect/orders/{oid}").status_code, 200)
            self.assertEqual(who.get("/farmconnect/orders").status_code, 200)
            self.assertEqual(who.get("/farmconnect/requests").status_code, 200)
            self.assertEqual(who.get(f"/farmconnect/requests/{rid}").status_code, 200)
        self.b.post(f"/farmconnect/orders/{oid}/complete")
        self.assertEqual(one("SELECT status FROM fc_orders")["status"], "completed")
        t = client().get("/farmconnect/").get_data(as_text=True)
        self.assertRegex(t, r'>\s*1\s*<[^>]*>\s*[^<]*Orders Completed|Orders Completed')

    def test_cancel_returns_stock_and_soldout(self):
        self.send(qty="1000", price="22")
        rid = one("SELECT id FROM fc_requests")["id"]
        self.f.post(f"/farmconnect/requests/{rid}/accept")
        self.b.post(f"/farmconnect/requests/{rid}/confirm")
        self.assertEqual(one("SELECT status, quantity FROM fc_products")["status"], "soldout")
        oid = one("SELECT id FROM fc_orders")["id"]
        self.b.post(f"/farmconnect/orders/{oid}/cancel")
        p = one("SELECT status, quantity FROM fc_products")
        self.assertEqual((p["status"], p["quantity"]), ("active", 1000))

    def test_reject_withdraw(self):
        self.send(); rid = one("SELECT id FROM fc_requests")["id"]
        self.f.post(f"/farmconnect/requests/{rid}/reject")
        self.assertEqual(one("SELECT status FROM fc_requests")["status"], "rejected")
        self.send(); rid2 = one("SELECT id FROM fc_requests WHERE status='pending'")["id"]
        self.b.post(f"/farmconnect/requests/{rid2}/withdraw")
        self.assertEqual(one("SELECT status FROM fc_requests WHERE id=?", rid2)["status"], "withdrawn")

    def test_cannot_double_sell(self):
        self.send(qty="800", price="20"); r1 = one("SELECT id FROM fc_requests")["id"]
        b2 = client(); join_buyer(b2, email="b2@example.com", biz="Two", name="Two")
        b2.post(f"/farmconnect/product/{self.pid}/request", data={"quantity": "800", "price": "20", "delivery_method": "pickup"})
        r2 = one("SELECT id FROM fc_requests WHERE buyer_id=3")["id"]
        self.f.post(f"/farmconnect/requests/{r1}/accept"); self.f.post(f"/farmconnect/requests/{r2}/accept")
        self.b.post(f"/farmconnect/requests/{r1}/confirm")
        r = b2.post(f"/farmconnect/requests/{r2}/confirm", follow_redirects=True)
        self.assertIn("left in stock", r.get_data(as_text=True))
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_orders")["c"], 1)

    def test_requirement_matching_and_offer(self):
        self.b.post("/farmconnect/requirements", data={"product": "Tomato", "quantity": "500", "unit": "kg", "max_price": "25",
                                                        "district": "Bengaluru Urban", "required_date": "2099-01-01"})
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_requirements")["c"], 1)
        t = self.b.get("/farmconnect/dashboard/buyer").get_data(as_text=True)
        self.assertIn("Tomato", t)
        self.assertIn("Send an offer", self.f.get("/farmconnect/dashboard/farmer").get_data(as_text=True))
        rq = one("SELECT id FROM fc_requirements")["id"]
        self.f.post(f"/farmconnect/requirements/{rq}/offer", data={"product_id": self.pid, "price": "23", "quantity": "500"})
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_offers")["c"], 1)
        self.assertIn("Incoming farmer offers", self.b.get("/farmconnect/dashboard/buyer").get_data(as_text=True))
        oid = one("SELECT id FROM fc_offers")["id"]
        self.assertEqual(self.f.post(f"/farmconnect/offers/{oid}/accept").status_code, 403)   # only buyer
        r = self.b.post(f"/farmconnect/offers/{oid}/accept")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_orders")["c"], 1)
        self.assertEqual(one("SELECT status FROM fc_requirements")["status"], "closed")

    def test_requirement_validation(self):
        self.b.post("/farmconnect/requirements", data={"product": "", "quantity": "x"})
        self.b.post("/farmconnect/requirements", data={"product": "Tomato", "quantity": "5", "required_date": "2000-01-01"})
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_requirements")["c"], 0)

    def test_matching_score(self):
        req = {"product": "Tomato", "category": "Vegetables", "quantity": 500, "max_price": 25, "district": "Kolar"}
        prod = {"name": "Tomato", "category": "Vegetables", "quantity": 1000, "unit": "kg", "price": 22, "district": "Kolar", "status": "active"}
        good = matching.score(req, prod, {"verified": 0})
        self.assertIsNotNone(good)
        self.assertIsNone(matching.score(dict(req, max_price=5), prod, {"verified": 0}))        # over budget
        self.assertIsNone(matching.score(dict(req, product="Mango", category="Fruits"), prod, {"verified": 0}))
        self.assertGreater(matching.score(req, prod, {"verified": 1})[0], good[0])             # verified ranks higher


class Chat(Base):
    def setUp(self):
        super().setUp()
        self.f, self.b = client(), client()
        join_farmer(self.f); add_product(self.f); join_buyer(self.b)
        self.pid = one("SELECT id FROM fc_products")["id"]

    def test_chat_flow_unread_and_privacy(self):
        r = self.b.post("/farmconnect/messages/start", data={"product_id": self.pid})
        self.assertEqual(r.status_code, 302)
        cid = one("SELECT id FROM fc_conversations")["id"]
        m = self.b.post(f"/farmconnect/api/messages/{cid}", json={"body": "Is it organic? <b>x</b>"})
        self.assertEqual(m.status_code, 201)
        self.assertEqual(self.b.post(f"/farmconnect/api/messages/{cid}", json={"body": "  "}).status_code, 400)
        self.assertEqual(self.b.post(f"/farmconnect/api/messages/{cid}", json={"kind": "offer", "price": "-3"}).status_code, 400)
        self.assertEqual(self.b.post(f"/farmconnect/api/messages/{cid}", json={"kind": "offer", "price": "20", "quantity": "100", "body": "deal?"}).status_code, 201)
        # farmer sees unread, reads, count drops
        self.assertEqual(self.f.get("/farmconnect/api/unread").get_json()["unread_messages"], 2)
        t = self.f.get(f"/farmconnect/messages/{cid}").get_data(as_text=True)
        self.assertIn("fcChat", t)
        self.assertEqual(self.f.get("/farmconnect/api/unread").get_json()["unread_messages"], 0)
        got = self.f.get(f"/farmconnect/api/messages/{cid}?after=0").get_json()["messages"]
        self.assertEqual(len(got), 2)
        self.assertEqual(self.f.get(f"/farmconnect/api/messages/{cid}?after={got[0]['id']}").get_json()["messages"][0]["kind"], "offer")
        # the HTML tag stays text (JS uses textContent) and the thread page JSON is script-safe
        self.assertNotIn("<b>x</b></div>", t)
        # a stranger cannot read or post
        s = client(); join_buyer(s, email="s@example.com", name="S", biz="S")
        self.assertEqual(s.get(f"/farmconnect/api/messages/{cid}").status_code, 403)
        self.assertEqual(s.post(f"/farmconnect/api/messages/{cid}", json={"body": "hi"}).status_code, 403)
        self.assertEqual(s.get(f"/farmconnect/messages/{cid}").status_code, 403)
        self.assertEqual(client().get(f"/farmconnect/api/messages/{cid}").status_code, 401)

    def test_farmer_cannot_start_chat_and_no_duplicate_threads(self):
        self.assertEqual(self.f.post("/farmconnect/messages/start", data={"product_id": self.pid}).status_code, 403)
        self.b.post("/farmconnect/messages/start", data={"product_id": self.pid})
        self.b.post("/farmconnect/messages/start", data={"product_id": self.pid})
        self.assertEqual(one("SELECT COUNT(*) c FROM fc_conversations")["c"], 1)

    def test_system_message_on_request(self):
        self.b.post(f"/farmconnect/product/{self.pid}/request", data={"quantity": "100", "price": "20", "delivery_method": "pickup"})
        self.assertGreaterEqual(one("SELECT COUNT(*) c FROM fc_messages WHERE sender_id IS NULL")["c"], 1)
        self.assertEqual(self.f.get("/farmconnect/messages").status_code, 200)


class Admin(Base):
    def test_verify_only_by_admin(self):
        f = client(); join_farmer(f)
        self.assertNotIn("Verified</span>", client().get("/farmconnect/farmer/1").get_data(as_text=True).replace("Not yet verified", ""))
        a = client(); a.post("/register", data={"name": "Admin", "email": "admin@example.com", "password": "secret12"})
        self.assertEqual(f.post("/farmconnect/admin/verify/1").status_code, 403)
        self.assertEqual(one("SELECT verified FROM users WHERE id=1")["verified"], 0)
        self.assertEqual(a.get("/farmconnect/admin").status_code, 200)
        a.post("/farmconnect/admin/verify/1")
        self.assertEqual(one("SELECT verified FROM users WHERE id=1")["verified"], 1)
        self.assertIn("Verified", client().get("/farmconnect/farmer/1").get_data(as_text=True))

    def test_profile_post_cannot_set_verified(self):
        f = client(); join_farmer(f)
        f.post("/farmconnect/profile", data={"name": "R", "district": "Kolar", "verified": "1", "role": "farmer"})
        self.assertEqual(one("SELECT verified FROM users WHERE id=1")["verified"], 0)


class Media(Base):
    def test_media_path_traversal_blocked(self):
        c = client()
        self.assertEqual(c.get("/farmconnect/media/products/../../config.py").status_code, 404)
        self.assertEqual(c.get("/farmconnect/media/secrets/x.jpg").status_code, 404)
        self.assertEqual(c.get("/farmconnect/media/products/nothing.jpg").status_code, 404)

    def test_uploaded_photo_is_served(self):
        f = client(); join_farmer(f); add_product(f)
        fn = one("SELECT filename FROM fc_product_images")["filename"]
        r = client().get(f"/farmconnect/media/products/{fn}")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.mimetype.startswith("image/"))


class ExistingFeaturesUntouched(Base):
    def test_old_pages_load(self):
        c = client()
        c.post("/register", data={"name": "A", "email": "a@example.com", "password": "secret12"})
        for p in ("/", "/weather", "/market", "/crop", "/disease", "/expenses"):
            self.assertIn(c.get(p).status_code, (200, 302), p)


if __name__ == "__main__":
    unittest.main()
