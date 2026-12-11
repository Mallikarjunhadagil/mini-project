"""Optional: load clearly labelled DEMO records so you can try Farm Connect without real users.

    python tools/seed_demo.py            add demo farmers, buyers, listings and a requirement
    python tools/seed_demo.py --remove   delete everything this script added (and nothing else)

Every demo row carries is_demo=1, shows a DEMO badge in the pages and puts a banner on top of Farm Connect.
Demo accounts use the password  demo1234  and the e-mail domain @demo.farmconnect.invalid (not a real domain).
Do NOT run this on a live site."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash  # noqa: E402

import config  # noqa: E402
import db  # noqa: E402

FARMERS = [
    ("Demo Farmer - Ramesh", "ramesh", "Kolar", "Vemagal"), ("Demo Farmer - Lakshmi", "lakshmi", "Tumakuru", "Sira"),
    ("Demo Farmer - Basavaraj", "basavaraj", "Belagavi", "Gokak"),
]
BUYERS = [
    ("Demo Buyer - Anita", "anita", "Bengaluru Urban", "Demo Green Plate Restaurant", "Restaurant"),
    ("Demo Buyer - Karthik", "karthik", "Mysuru", "Demo FreshMart Supermarket", "Supermarket"),
]
# name, category, qty kg, price, min order, grade, farmer index
LISTINGS = [
    ("Tomato", "Vegetables", 1200, 22, 50, "A", 0), ("Onion", "Vegetables", 3000, 17, 100, "B", 2),
    ("Potato", "Vegetables", 2000, 19, 100, "A", 2), ("Ragi", "Grains & Cereals", 1500, 34, 100, "A", 1),
    ("Banana", "Fruits", 800, 28, 40, "A", 1),
]


def main():
    db.init_db()
    import sqlite3
    conn = sqlite3.connect(config.DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if "--remove" in sys.argv:
        conn.execute("DELETE FROM fc_requirements WHERE is_demo=1")
        conn.execute("DELETE FROM fc_products WHERE is_demo=1")
        conn.execute("DELETE FROM users WHERE is_demo=1")
        conn.commit()
        print("Demo data removed.")
        return
    if conn.execute("SELECT 1 FROM users WHERE is_demo=1").fetchone():
        print("Demo data is already loaded. Use --remove first to reload it.")
        return
    pw = generate_password_hash("demo1234")
    fids, bids = [], []
    for name, slug, district, village in FARMERS:
        cur = conn.execute("INSERT INTO users (name, email, password_hash, role, district, village, is_demo) VALUES (?,?,?,?,?,?,1)",
                           (name, f"{slug}@demo.farmconnect.invalid", pw, "farmer", district, village))
        fids.append(cur.lastrowid)
    for name, slug, district, biz, btype in BUYERS:
        cur = conn.execute("INSERT INTO users (name, email, password_hash, role, district, business_name, business_type, is_demo) VALUES (?,?,?,?,?,?,?,1)",
                           (name, f"{slug}@demo.farmconnect.invalid", pw, "buyer", district, biz, btype))
        bids.append(cur.lastrowid)
    for name, cat, qty, price, mn, grade, fi in LISTINGS:
        conn.execute("""INSERT INTO fc_products (farmer_id, name, category, quantity, unit, price, min_order, grade, district, village, description, is_demo)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,1)""",
                     (fids[fi], name, cat, qty, "kg", price, mn, grade, FARMERS[fi][2], FARMERS[fi][3], "Demo listing - not a real product."))
    conn.execute("""INSERT INTO fc_requirements (buyer_id, product, category, quantity, max_price, district, notes, is_demo)
                    VALUES (?,?,?,?,?,?,?,1)""", (bids[0], "Tomato", "Vegetables", 500, 25, "Bengaluru Urban", "Demo requirement"))
    conn.commit()
    print(f"Added {len(FARMERS)} demo farmers, {len(BUYERS)} demo buyers, {len(LISTINGS)} listings, 1 requirement.")
    print("Log in with  ramesh@demo.farmconnect.invalid  or  anita@demo.farmconnect.invalid  (password demo1234).")


if __name__ == "__main__":
    main()
