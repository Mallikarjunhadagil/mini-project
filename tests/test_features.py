"""Order tracking, stock-on-delivery, reviews, yield estimator, crop calendar, profit report, price alerts."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "feat.db")
config.UPLOAD_DIR = os.path.join(_tmp, "uploads")
config.OPENWEATHER_API_KEY = ""
config.DATA_GOV_API_KEY = ""

import app as app_module  # noqa: E402
import db  # noqa: E402
import farmtools  # noqa: E402
from services import crop_calendar, yield_est  # noqa: E402

F = {"name": "Ramesh", "email": "ramesh@example.com", "phone": "9876543210", "password": "secret12", "confirm_password": "secret12"}
B = {"business_name": "Fresh Mart", "name": "Anita", "email": "anita@example.com", "phone": "9123456780", "business_type": "Supermarket",
     "business_location": "Kolar", "password": "secret12", "confirm_password": "secret12"}


def q(sql, *a):
    with app_module.app.app_context():
        return db.get_db().execute(sql, a).fetchone()


class Orders(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        app_module.app.config["TESTING"] = True
        self.f, self.b = app_module.app.test_client(), app_module.app.test_client()
        self.f.post("/farmer/register", data=F)
        self.b.post("/buyer/register", data=B)
        with app_module.app.app_context():
            c = db.get_db()
            c.execute("INSERT INTO fc_products (farmer_id,name,category,quantity,unit,price,min_order,district) VALUES (1,'Tomato','Vegetables',1000,'kg',20,10,'Kolar')")
            c.execute("""INSERT INTO fc_orders (product_id,product_name,buyer_id,farmer_id,quantity,price) VALUES (1,'Tomato',2,1,300,22)""")
            c.execute("UPDATE fc_products SET quantity=700 WHERE id=1")     # 300 kg reserved by the order
            c.commit()

    def act(self, client, action, **data):
        return client.post(f"/farmconnect/orders/1/{action}", data=data, follow_redirects=True)

    def test_tracking_steps(self):
        self.act(self.f, "pack")
        self.assertEqual(q("SELECT status FROM fc_orders WHERE id=1")[0], "packed")
        self.act(self.f, "dispatch")
        self.assertEqual(q("SELECT status FROM fc_orders WHERE id=1")[0], "out")
        self.act(self.b, "pack")                                   # buyers cannot move the tracking
        self.assertEqual(q("SELECT status FROM fc_orders WHERE id=1")[0], "out")
        t = self.b.get("/farmconnect/orders/1").get_data(as_text=True)
        self.assertIn("Out for delivery", t)

    def test_full_delivery_updates_stock_and_sold(self):
        self.act(self.f, "complete", delivered_qty="300")
        o = q("SELECT status, delivered_qty FROM fc_orders WHERE id=1")
        p = q("SELECT quantity, sold_qty FROM fc_products WHERE id=1")
        self.assertEqual((o[0], o[1]), ("completed", 300))
        self.assertEqual((p[0], p[1]), (700, 300))

    def test_short_delivery_returns_stock(self):
        self.act(self.f, "complete", delivered_qty="250")
        p = q("SELECT quantity, sold_qty FROM fc_products WHERE id=1")
        self.assertEqual((p[0], p[1]), (750, 250))
        r = self.act(self.f, "complete", delivered_qty="300")        # closed order cannot be completed again
        self.assertEqual(q("SELECT sold_qty FROM fc_products WHERE id=1")[0], 250)

    def test_bad_delivered_quantity_rejected(self):
        self.act(self.f, "complete", delivered_qty="999")
        self.assertEqual(q("SELECT status FROM fc_orders WHERE id=1")[0], "confirmed")

    def test_cancel_returns_stock_not_sold(self):
        self.act(self.b, "cancel")
        p = q("SELECT quantity, sold_qty FROM fc_products WHERE id=1")
        self.assertEqual((p[0], p[1]), (1000, 0))

    def test_review_rules(self):
        self.assertIn("after your order is completed", self.b.post("/farmconnect/orders/1/review", data={"rating": "5"}, follow_redirects=True).get_data(as_text=True))
        self.act(self.f, "complete", delivered_qty="300")
        self.b.post("/farmconnect/orders/1/review", data={"rating": "9"})
        self.assertIsNone(q("SELECT 1 FROM fc_reviews"))
        self.b.post("/farmconnect/orders/1/review", data={"rating": "4", "comment": "Fresh"})
        self.b.post("/farmconnect/orders/1/review", data={"rating": "1"})   # only one review per order
        self.assertEqual(q("SELECT COUNT(*), MAX(rating) FROM fc_reviews")[:], (1, 4))
        self.assertEqual(self.f.post("/farmconnect/orders/1/review", data={"rating": "5"}).status_code, 403)
        t = self.b.get("/farmconnect/farmer/1").get_data(as_text=True)
        self.assertIn("4.0", t)
        self.assertIn("Fresh", t)


class Tools(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        app_module.app.config["TESTING"] = True
        self.f, self.b = app_module.app.test_client(), app_module.app.test_client()
        self.f.post("/farmer/register", data=F)
        self.b.post("/buyer/register", data=B)

    def test_yield_math(self):
        r = yield_est.estimate("rice", 1, "hectare", None, "canal", "medium", None, 2000)
        self.assertEqual((r["low"], r["expected"], r["high"]), (2000, 3000, 5000))
        self.assertEqual(r["revenue"]["expected"], 60000)                  # 3000 kg = 30 quintal x 2000
        self.assertAlmostEqual(yield_est.estimate("rice", 2.471, "acre", None, "canal", "medium")["hectares"], 1.0, places=2)
        self.assertLess(yield_est.estimate("rice", 1, "hectare", None, "rainfed", "low")["expected"], 3000)
        for bad in [("nope", 1, "acre"), ("rice", 0, "acre"), ("rice", 1, "mile")]:
            with self.assertRaises(ValueError):
                yield_est.estimate(*bad, None, "canal", "medium")

    def test_yield_page(self):
        r = self.f.post("/farm/yield", data={"crop": "maize", "area": "2", "unit": "acre", "soil": "Red", "irrigation": "drip",
                                             "fertiliser": "high", "price": "2000", "N": "80", "P": "48", "K": "20",
                                             "temperature": "22", "humidity": "65", "ph": "6.2", "rainfall": "85"})
        t = r.get_data(as_text=True)
        self.assertEqual(r.status_code, 200)
        self.assertIn("Expected", t)
        self.assertIn("Possible revenue", t)
        t2 = self.f.post("/farm/yield", data={"crop": "maize", "area": "-1", "unit": "acre", "irrigation": "canal", "fertiliser": "medium"}).get_data(as_text=True)
        self.assertIn("greater than zero", t2)
        t3 = self.f.post("/farm/yield", data={"crop": "maize", "area": "1", "unit": "acre", "irrigation": "canal", "fertiliser": "medium", "N": "1"}).get_data(as_text=True)
        self.assertIn("required", t3)

    def test_calendar(self):
        from datetime import date
        for c in crop_calendar.crops():
            tasks = crop_calendar.build(c, date(2027, 6, 15))["tasks"]
            self.assertTrue(any(t["kind"] == "key" for t in tasks), c)
            self.assertEqual(tasks, sorted(tasks, key=lambda x: x["date"]))
        t = self.f.get("/farm/calendar?crop=rice&start=2027-06-15").get_data(as_text=True)
        self.assertIn("Harvest time", t)
        self.assertIn("Choose a crop", self.f.get("/farm/calendar?crop=zzz").get_data(as_text=True))

    def test_profit_report(self):
        with app_module.app.app_context():
            c = db.get_db()
            c.execute("INSERT INTO expenses (user_id,crop,land_area,seeds,fertilizer,expense_date) VALUES (1,'tomato',1,1000,2000,'2026-01-01')")
            c.execute("INSERT INTO fc_products (farmer_id,name,category,quantity,price,min_order) VALUES (1,'Tomato','Vegetables',10,20,1)")
            c.execute("INSERT INTO fc_orders (product_id,product_name,buyer_id,farmer_id,quantity,price,status,delivered_qty) VALUES (1,'Tomato',2,1,300,20,'completed',250)")
            c.commit()
        t = self.f.get("/farm/profit").get_data(as_text=True)
        self.assertIn("Rs 3,000", t)       # costs
        self.assertIn("Rs 5,000", t)       # 250 kg x 20
        self.assertIn("Rs 2,000", t)       # profit

    def test_alerts_flow(self):
        self.f.post("/farm/alerts", data={"crop": "Tomato", "direction": "above", "target": "1500"})
        self.f.post("/farm/alerts", data={"crop": "", "direction": "above", "target": "1500"})
        self.assertEqual(q("SELECT COUNT(*) FROM price_alerts")[0], 1)
        live = {"mode": "live", "source": "x", "latest_market_date": "2026-12-09",
                "records": [{"modal_price": 1800}, {"modal_price": 1200}]}
        with mock.patch("services.market.get_prices", return_value=live):
            t = self.f.get("/farm/alerts").get_data(as_text=True)
            self.f.get("/farm/alerts")
        self.assertIn("Target reached", t)
        self.assertEqual(q("SELECT COUNT(*) FROM fc_notifications WHERE user_id=1 AND text LIKE 'Price alert%'")[0], 1)   # once a day
        demo = dict(live, mode="demo")
        with mock.patch("services.market.get_prices", return_value=demo):
            self.f.post("/farm/alerts/1/delete")
            self.f.post("/farm/alerts", data={"crop": "Onion", "direction": "above", "target": "100"})
            self.f.get("/farm/alerts")
        self.assertEqual(q("SELECT COUNT(*) FROM fc_notifications WHERE user_id=1 AND text LIKE 'Price alert%'")[0], 1)   # sample data never alerts

    def test_alert_owner_only_and_role_guard(self):
        self.f.post("/farm/alerts", data={"crop": "tomato", "direction": "below", "target": "10"})
        self.b.post("/farm/alerts/1/delete")
        self.assertEqual(q("SELECT COUNT(*) FROM price_alerts")[0], 1)
        for p in ["/farm/yield", "/farm/calendar", "/farm/profit", "/farm/alerts"]:
            self.assertEqual(self.b.get(p).status_code, 302, p)
            self.assertEqual(app_module.app.test_client().get(p).status_code, 302, p)


class Migration(unittest.TestCase):
    def test_old_database_gets_new_columns(self):
        import sqlite3
        from farmconnect import schema
        con = sqlite3.connect(":memory:")
        con.executescript("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, password_hash TEXT, role TEXT);"
                          "CREATE TABLE fc_orders (id INTEGER PRIMARY KEY, product_id INT, product_name TEXT, buyer_id INT, farmer_id INT, quantity REAL, price REAL);"
                          "CREATE TABLE fc_products (id INTEGER PRIMARY KEY, farmer_id INT, name TEXT, category TEXT, quantity REAL, price REAL);")
        schema.EXTRA_COLUMNS  # exists
        for table, cols in schema.EXTRA_COLUMNS.items():
            if not con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone():
                continue          # tables created fresh by SCHEMA already have these columns
            have = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
            for col, decl in cols.items():
                if col not in have:
                    con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
        self.assertIn("sold_qty", {r[1] for r in con.execute("PRAGMA table_info(fc_products)")})


if __name__ == "__main__":
    unittest.main()
