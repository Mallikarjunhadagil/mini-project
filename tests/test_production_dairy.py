"""Production record, animals, reminders, dairy payments, cattle trades, fodder planner."""
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

_tmp = tempfile.mkdtemp()
config.DATABASE = os.path.join(_tmp, "prod.db")
config.UPLOAD_DIR = os.path.join(_tmp, "uploads")

import app as app_module  # noqa: E402
import db  # noqa: E402
import farmdairy  # noqa: E402
import security  # noqa: E402

F = {"name": "Ramesh", "email": "ramesh@example.com", "phone": "9876543210", "password": "secret12", "confirm_password": "secret12"}
F2 = dict(F, name="Suresh", email="suresh@example.com", phone="9876500000")
B = {"business_name": "Fresh Mart", "name": "Anita", "email": "anita@example.com", "phone": "9123456780", "business_type": "Supermarket",
     "business_location": "Kolar", "password": "secret12", "confirm_password": "secret12"}
TODAY = date.today().isoformat()


def q(sql, *a):
    with app_module.app.app_context():
        return db.get_db().execute(sql, a).fetchone()


def run(sql, *a):
    with app_module.app.app_context():
        c = db.get_db()
        c.execute(sql, a)
        c.commit()


class Base(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        security._hits.clear()
        app_module.app.config["TESTING"] = True
        self.c = app_module.app.test_client()
        self.c.post("/farmer/register", data=F)

    def animal(self, tag="Gauri", kind="Cross-bred cow", **extra):
        self.c.post("/farm/dairy/animals/add", data=dict({"tag": tag, "kind": kind, "source": "born"}, **extra))
        return q("SELECT id FROM animals WHERE tag=?", tag)[0]


class Production(Base):
    def test_harvest_units_and_stock(self):
        self.c.post("/farm/production/harvest", data={"crop": "Tomato", "harvest_date": TODAY, "quantity": "20", "unit": "quintal", "area": "2", "home_use": "1"})
        h = q("SELECT * FROM harvests")
        self.assertEqual((h["crop"], h["quantity_kg"], h["home_use_kg"]), ("tomato", 2000, 100))
        self.c.post("/farm/sales", data={"crop": "tomato", "quantity": "5", "unit": "quintal", "price": "10", "sale_date": TODAY, "sold_where": "Local market"})
        html = self.c.get("/farm/production").get_data(as_text=True)
        self.assertIn("1,000 kg", html)      # per acre
        self.assertIn("1,400 kg", html)      # in hand = 2000 - 100 - 500

    def test_bad_harvests_rejected(self):
        for bad in ({"crop": "", "quantity": "5"}, {"crop": "x", "quantity": "-1"}, {"crop": "x", "quantity": "5", "home_use": "9"},
                    {"crop": "x", "quantity": "5", "harvest_date": "2999-01-01"}, {"crop": "x", "quantity": "5", "unit": "ton"}):
            self.c.post("/farm/production/harvest", data=dict({"harvest_date": TODAY, "unit": "kg"}, **bad))
        self.assertEqual(q("SELECT COUNT(*) FROM harvests")[0], 0)

    def test_private_to_owner(self):
        self.c.post("/farm/production/harvest", data={"crop": "ragi", "harvest_date": TODAY, "quantity": "50", "unit": "kg"})
        hid = q("SELECT id FROM harvests")[0]
        other = app_module.app.test_client()
        other.post("/farmer/register", data=F2)
        self.assertNotIn("ragi", other.get("/farm/production").get_data(as_text=True))
        other.post(f"/farm/production/harvest/{hid}/delete")
        self.assertEqual(q("SELECT COUNT(*) FROM harvests")[0], 1)


class Animals(Base):
    def test_add_and_duplicate(self):
        self.animal()
        self.animal()
        self.assertEqual(q("SELECT COUNT(*) FROM animals")[0], 1)

    def test_bought_animal_creates_trade_and_profit(self):
        self.c.post("/farm/dairy/animals/add", data={"tag": "Lakshmi", "kind": "Buffalo", "source": "bought", "price": "60000"})
        aid = q("SELECT id FROM animals")[0]
        self.assertEqual(q("SELECT amount FROM cattle_trades WHERE kind='buy'")[0], 60000)
        self.c.post(f"/farm/dairy/animals/{aid}/close", data={"outcome": "sold", "price": "70000"})
        self.assertEqual(q("SELECT status FROM animals")[0], "sold")
        html = self.c.get("/farm/profit").get_data(as_text=True)
        self.assertIn("Cattle sold Rs 70,000", html)
        self.assertIn("Cattle bought Rs 60,000", html)

    def test_sale_needs_price(self):
        aid = self.animal()
        self.c.post(f"/farm/dairy/animals/{aid}/close", data={"outcome": "sold"})
        self.assertEqual(q("SELECT status FROM animals")[0], "active")

    def test_insemination_sets_expected_calving(self):
        aid = self.animal(kind="Buffalo")
        self.c.post(f"/farm/dairy/animals/{aid}/event", data={"kind": "Insemination (AI / natural)", "event_date": TODAY})
        due = q("SELECT next_due FROM animal_events")[0]
        self.assertEqual(due, (date.today() + timedelta(days=310)).isoformat())

    def test_repeat_days_and_overdue_reminder(self):
        aid = self.animal()
        past = (date.today() - timedelta(days=200)).isoformat()
        self.c.post(f"/farm/dairy/animals/{aid}/event", data={"kind": "Vaccination", "event_date": past, "repeat_days": "180"})
        html = self.c.get("/farm/dairy").get_data(as_text=True)
        self.assertIn("was due 20 day(s) ago", html)

    def test_future_event_and_foreign_animal_rejected(self):
        aid = self.animal()
        self.c.post(f"/farm/dairy/animals/{aid}/event", data={"kind": "Vaccination", "event_date": "2999-01-01"})
        self.assertEqual(q("SELECT COUNT(*) FROM animal_events")[0], 0)
        other = app_module.app.test_client()
        other.post("/farmer/register", data=F2)
        other.post(f"/farm/dairy/animals/{aid}/event", data={"kind": "Vaccination", "event_date": TODAY})
        other.post(f"/farm/dairy/animals/{aid}/close", data={"outcome": "died"})
        self.assertEqual(q("SELECT COUNT(*) FROM animal_events")[0], 0)
        self.assertEqual(q("SELECT status FROM animals")[0], "active")

    def test_milk_per_animal(self):
        aid = self.animal()
        self.c.post("/farm/dairy/milk", data={"milk_date": TODAY, "shift": "morning", "litres": "8", "rate": "40", "animal_id": str(aid)})
        self.assertEqual(q("SELECT animal_id FROM milk_log")[0], aid)
        self.assertIn("8 L", self.c.get("/farm/dairy/animals").get_data(as_text=True))
        other = app_module.app.test_client()
        other.post("/farmer/register", data=F2)
        other.post("/farm/dairy/milk", data={"milk_date": TODAY, "shift": "morning", "litres": "5", "rate": "40", "animal_id": str(aid)})
        self.assertEqual(q("SELECT COUNT(*) FROM milk_log")[0], 1)

    def test_herd_drop_warning(self):
        for i in range(14):
            d = (date.today() - timedelta(days=i)).isoformat()
            self.c.post("/farm/dairy/milk", data={"milk_date": d, "shift": "morning", "litres": "10" if i >= 7 else "6", "rate": "40"})
        self.assertIn("Milk is down", self.c.get("/farm/dairy").get_data(as_text=True))

    def test_reminder_job_sends_once_a_day(self):
        aid = self.animal()
        soon = (date.today() + timedelta(days=2)).isoformat()
        self.c.post(f"/farm/dairy/animals/{aid}/event", data={"kind": "Vaccination", "event_date": TODAY, "next_due": soon})
        with app_module.app.app_context():
            conn = db.get_db()
            self.assertEqual(farmdairy.remind_due(conn), 1)
            self.assertEqual(farmdairy.remind_due(conn), 0)


class Payments(Base):
    def test_balance(self):
        self.c.post("/farm/dairy/milk", data={"milk_date": TODAY, "shift": "morning", "litres": "10", "rate": "40"})
        self.c.post("/farm/dairy/payments", data={"pay_date": TODAY, "amount": "150"})
        html = self.c.get("/farm/dairy/payments").get_data(as_text=True)
        self.assertIn("Rs 400", html)
        self.assertIn("Rs 250", html)

    def test_invalid_payment(self):
        self.c.post("/farm/dairy/payments", data={"pay_date": TODAY, "amount": "-5"})
        self.assertEqual(q("SELECT COUNT(*) FROM dairy_payments")[0], 0)


class Fodder(Base):
    def test_plan_and_bad_input(self):
        html = self.c.post("/farm/dairy/fodder", data={"animals": "4", "weight": "400", "milk": "10", "green": "2", "dry": "6", "conc": "28"}).get_data(as_text=True)
        self.assertIn("Rs 28,800", html)
        bad = self.c.post("/farm/dairy/fodder", data={"animals": "0", "weight": "400", "milk": "10"}).get_data(as_text=True)
        self.assertIn("Check the number of animals", bad)


class Access(unittest.TestCase):
    def setUp(self):
        if os.path.exists(config.DATABASE):
            os.remove(config.DATABASE)
        db.init_db()
        security._hits.clear()
        app_module.app.config["TESTING"] = True

    def test_buyer_and_anonymous_blocked(self):
        paths = ["/farm/production", "/farm/dairy/animals", "/farm/dairy/payments", "/farm/dairy/fodder"]
        anon = app_module.app.test_client()
        for p in paths:
            self.assertEqual(anon.get(p).status_code, 302)
        buyer = app_module.app.test_client()
        buyer.post("/buyer/register", data=B)
        for p in paths:
            r = buyer.get(p)
            self.assertEqual(r.status_code, 302)
            self.assertNotIn("/farm/", r.headers["Location"])
        buyer.post("/farm/production/harvest", data={"crop": "x", "harvest_date": TODAY, "quantity": "5", "unit": "kg"})
        self.assertEqual(q("SELECT COUNT(*) FROM harvests")[0], 0)

    def test_new_tables_exist(self):
        for t in ("harvests", "animals", "animal_events", "cattle_trades", "dairy_payments"):
            self.assertIsNotNone(q("SELECT 1 FROM sqlite_master WHERE name=?", t), t)
        with app_module.app.app_context():
            self.assertIn("animal_id", [r[1] for r in db.get_db().execute("PRAGMA table_info(milk_log)")])


if __name__ == "__main__":
    unittest.main()
