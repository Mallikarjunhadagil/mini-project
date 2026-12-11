"""Farm Money tabs, local sales, dairy log, milk estimator, period filter."""
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "money.db")
config.UPLOAD_DIR = os.path.join(_tmp, "uploads")

import app as app_module  # noqa: E402
import db  # noqa: E402
import security  # noqa: E402
from services import dairy  # noqa: E402

F = {"name": "Ramesh", "email": "ramesh@example.com", "phone": "9876543210", "password": "secret12", "confirm_password": "secret12"}
B = {"business_name": "Fresh Mart", "name": "Anita", "email": "anita@example.com", "phone": "9123456780", "business_type": "Supermarket",
     "business_location": "Kolar", "password": "secret12", "confirm_password": "secret12"}
TODAY = date.today().isoformat()
OLD = (date.today() - timedelta(days=100)).isoformat()


def q(sql, *a):
    with app_module.app.app_context():
        return db.get_db().execute(sql, a).fetchone()


class Money(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        security._hits.clear()
        app_module.app.config["TESTING"] = True
        self.c = app_module.app.test_client()
        self.c.post("/farmer/register", data=F)

    def test_tabs_and_sidebar(self):
        for p in ["/expenses", "/farm/profit", "/farm/dairy"]:
            t = self.c.get(p).get_data(as_text=True)
            self.assertIn("Invested (expenses)", t, p)
            self.assertIn("Dairy (milk)", t, p)
            self.assertIn("Farm Money", t, p)
        self.assertNotIn("Profit Report", self.c.get("/expenses").get_data(as_text=True))

    def test_local_sales_count_toward_profit(self):
        with app_module.app.app_context():
            c = db.get_db()
            c.execute("INSERT INTO expenses (user_id,crop,land_area,seeds,expense_date) VALUES (1,'tomato',1,4000,?)", (TODAY,))
            c.commit()
        self.c.post("/farm/sales", data={"crop": "Tomato", "quantity": "2", "unit": "quintal", "price": "1500", "place": "Local market", "sale_date": TODAY})
        self.assertEqual(q("SELECT amount FROM farm_sales")[0], 3000)
        t = self.c.get("/farm/profit").get_data(as_text=True)
        self.assertIn("Rs 4,000", t)
        self.assertIn("Rs 3,000", t)
        self.assertIn("-Rs 1,000", t)                                # a loss of 1000

    def test_sale_validation_and_owner_only(self):
        for bad in [{"crop": "", "quantity": "1", "price": "1"}, {"crop": "a", "quantity": "-1", "price": "1"},
                    {"crop": "a", "quantity": "1", "price": "1", "unit": "bag"}, {"crop": "a", "quantity": "1", "price": "1", "sale_date": "2999-01-01"}]:
            self.c.post("/farm/sales", data=dict({"unit": "kg", "sale_date": TODAY}, **bad))
        self.assertIsNone(q("SELECT 1 FROM farm_sales"))
        self.c.post("/farm/sales", data={"crop": "ragi", "quantity": "10", "unit": "kg", "price": "30", "sale_date": TODAY})
        other = app_module.app.test_client()
        other.post("/farmer/register", data=dict(F, email="o@example.com", phone="9000000001"))
        other.post("/farm/sales/1/delete")
        self.assertIsNotNone(q("SELECT 1 FROM farm_sales"))

    def test_period_filter(self):
        self.c.post("/farm/sales", data={"crop": "ragi", "quantity": "10", "unit": "kg", "price": "30", "sale_date": OLD})
        self.c.post("/farm/sales", data={"crop": "ragi", "quantity": "10", "unit": "kg", "price": "50", "sale_date": TODAY})
        allt = self.c.get("/farm/profit?period=all").get_data(as_text=True)
        self.assertIn("Rs 800", allt)
        month = self.c.get("/farm/profit?period=30d").get_data(as_text=True)
        self.assertIn("Rs 500", month)
        self.assertNotIn("Rs 800", month)

    def test_milk_entry_math_and_fat_formula(self):
        self.c.post("/farm/dairy/milk", data={"milk_date": TODAY, "shift": "morning", "litres": "10", "fat": "4", "rate": "35"})
        self.assertEqual(q("SELECT amount FROM milk_log")[0], 350)
        self.c.post("/farm/dairy/settings", data={"rate_per_fat": "8.5", "dairy_name": "Village society"})
        self.c.post("/farm/dairy/milk", data={"milk_date": TODAY, "shift": "evening", "litres": "6", "fat": "4.2"})     # rate from the fat formula
        r = q("SELECT rate, amount, dairy_name FROM milk_log ORDER BY id DESC LIMIT 1")
        self.assertEqual((r[0], r[1], r[2]), (35.7, 214.2, "Village society"))
        t = self.c.get("/farm/dairy").get_data(as_text=True)
        self.assertIn("16 L", t)
        self.assertIn("Daily price list", t)

    def test_milk_validation(self):
        base = {"milk_date": TODAY, "shift": "morning", "litres": "5", "fat": "4", "rate": "30"}
        for bad in [{"litres": "0"}, {"litres": "5000"}, {"fat": "20"}, {"rate": ""}, {"milk_date": "2999-01-01"}, {"shift": "noon"}]:
            self.c.post("/farm/dairy/milk", data=dict(base, **bad))
        self.assertIsNone(q("SELECT 1 FROM milk_log"))

    def test_dairy_in_profit_and_costs(self):
        self.c.post("/farm/dairy/milk", data={"milk_date": TODAY, "shift": "morning", "litres": "10", "fat": "4", "rate": "40"})
        self.c.post("/farm/dairy/cost", data={"cost_date": TODAY, "category": "Fodder", "amount": "150"})
        self.c.post("/farm/dairy/cost", data={"cost_date": TODAY, "category": "Magic", "amount": "150"})
        self.assertEqual(q("SELECT COUNT(*) FROM dairy_costs")[0], 1)
        t = self.c.get("/farm/profit").get_data(as_text=True)
        self.assertIn("Rs 400", t)
        self.assertIn("Rs 150", t)
        self.assertIn("Rs 250", t)                                   # 400 - 150

    def test_history_delete_owner_and_csv(self):
        self.c.post("/farm/dairy/milk", data={"milk_date": TODAY, "shift": "morning", "litres": "10", "fat": "4", "rate": "40"})
        other = app_module.app.test_client()
        other.post("/farmer/register", data=dict(F, email="o@example.com", phone="9000000001"))
        other.post("/farm/dairy/milk/1/delete")
        self.assertIsNotNone(q("SELECT 1 FROM milk_log"))
        csv_text = self.c.get("/farm/dairy/export.csv").get_data(as_text=True)
        self.assertIn("date,shift,litres", csv_text)
        self.assertIn("10.0,4.0,40.0,400.0", csv_text)
        self.assertNotIn("10.0", other.get("/farm/dairy/export.csv").get_data(as_text=True))
        self.c.post("/farm/dairy/milk/1/delete")
        self.assertIsNone(q("SELECT 1 FROM milk_log"))

    def test_buyers_and_anonymous_blocked(self):
        b = app_module.app.test_client()
        b.post("/buyer/register", data=B)
        for p in ["/farm/dairy", "/farm/yield/milk", "/farm/dairy/export.csv"]:
            self.assertEqual(b.get(p).status_code, 302, p)
            self.assertEqual(app_module.app.test_client().get(p).status_code, 302, p)
        self.assertEqual(b.post("/farm/dairy/milk", data={"milk_date": TODAY, "litres": "5", "rate": "30"}).status_code, 302)
        self.assertIsNone(q("SELECT 1 FROM milk_log"))

    def test_milk_estimator(self):
        r = dairy.estimate(4, 10, 300, 4.0, 8.5, True, 150, 500)
        self.assertEqual((r["rate"], r["litres_year"], r["revenue_year"], r["cost_year"], r["net_year"]), (34.0, 12000, 408000, 186000, 222000))
        for bad in [(0, 10, 300, 4, 30), (2, 100, 300, 4, 30), (2, 10, 10, 4, 30), (2, 10, 300, 20, 30), (2, 10, 300, 4, 0)]:
            with self.assertRaises(ValueError):
                dairy.estimate(*bad)
        with self.assertRaises(ValueError):
            dairy.estimate(2, 10, 300, None, 8, True)                 # price by fat needs the fat %
        t = self.c.post("/farm/yield/milk", data={"animals": "4", "litres": "10", "days": "300", "fat": "4", "price_mode": "fat", "price": "8.5",
                                                  "feed": "150", "other": "500"}).get_data(as_text=True)
        self.assertIn("408,000", t)
        self.assertIn("222,000", t)
        self.assertIn("Milk (dairy)", self.c.get("/farm/yield").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
