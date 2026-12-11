"""Farm Connect database tables, plus the small migration that adds Farm Connect columns to `users`."""

USER_COLUMNS = {
    "role": "TEXT NOT NULL DEFAULT 'farmer'",      # 'farmer' or 'buyer'
    "phone": "TEXT NOT NULL DEFAULT ''",           # digits only, kept private
    "share_phone": "INTEGER NOT NULL DEFAULT 0",   # 1 = person agreed to be contacted on WhatsApp
    "district": "TEXT NOT NULL DEFAULT ''",
    "village": "TEXT NOT NULL DEFAULT ''",
    "business_name": "TEXT NOT NULL DEFAULT ''",   # farm name for farmers, company for buyers
    "business_type": "TEXT NOT NULL DEFAULT ''",   # Restaurant, Hotel, ...
    "bio": "TEXT NOT NULL DEFAULT ''",
    "photo": "TEXT NOT NULL DEFAULT ''",
    "verified": "INTEGER NOT NULL DEFAULT 0",      # set ONLY by an administrator
    "verified_at": "TEXT",
    "is_demo": "INTEGER NOT NULL DEFAULT 0",
    "email_verified": "INTEGER NOT NULL DEFAULT 0",   # set only after a correct OTP sent to that email
    "phone_verified": "INTEGER NOT NULL DEFAULT 0",   # set only after a correct OTP sent to that phone
    "alert_email": "INTEGER NOT NULL DEFAULT 1",      # price alerts by email (only if the email is verified)
    "alert_sms": "INTEGER NOT NULL DEFAULT 0",        # price alerts by SMS (only if the phone is verified)
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS fc_products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit TEXT NOT NULL DEFAULT 'kg',
    price REAL NOT NULL,                 -- Rs per kg
    min_order REAL NOT NULL DEFAULT 1,   -- in kg
    harvest_date TEXT,
    grade TEXT NOT NULL DEFAULT 'A',
    district TEXT NOT NULL DEFAULT '',
    village TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',   -- active | paused | soldout
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_fc_products_status ON fc_products(status, category);
CREATE INDEX IF NOT EXISTS idx_fc_products_farmer ON fc_products(farmer_id);

CREATE TABLE IF NOT EXISTS fc_product_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES fc_products(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    position INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS fc_requirements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    quantity REAL NOT NULL,              -- kg
    max_price REAL,                      -- Rs per kg
    district TEXT NOT NULL DEFAULT '',
    required_date TEXT,
    notes TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open', -- open | closed
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS fc_offers (          -- a farmer answering a buyer requirement
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    requirement_id INTEGER NOT NULL REFERENCES fc_requirements(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES fc_products(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    price REAL NOT NULL,
    quantity REAL NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',   -- pending | accepted | declined
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (requirement_id, product_id)
);

CREATE TABLE IF NOT EXISTS fc_requests (        -- purchase requests
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES fc_products(id) ON DELETE CASCADE,
    buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    quantity REAL NOT NULL,              -- kg
    price REAL NOT NULL,                 -- Rs per kg currently on the table
    delivery_method TEXT NOT NULL DEFAULT 'pickup',
    needed_by TEXT,
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',  -- pending | countered | accepted | rejected | withdrawn | confirmed
    last_actor INTEGER,                       -- who made the latest move
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_fc_requests_farmer ON fc_requests(farmer_id, status);
CREATE INDEX IF NOT EXISTS idx_fc_requests_buyer ON fc_requests(buyer_id, status);

CREATE TABLE IF NOT EXISTS fc_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    request_id INTEGER REFERENCES fc_requests(id) ON DELETE SET NULL,
    product_id INTEGER NOT NULL REFERENCES fc_products(id) ON DELETE CASCADE,
    product_name TEXT NOT NULL,
    buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    quantity REAL NOT NULL,
    price REAL NOT NULL,
    delivery_method TEXT NOT NULL DEFAULT 'pickup',
    delivery_date TEXT,
    delivery_note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'confirmed',   -- confirmed | arranged | packed | out | completed | cancelled
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_fc_orders_farmer ON fc_orders(farmer_id, status);
CREATE INDEX IF NOT EXISTS idx_fc_orders_buyer ON fc_orders(buyer_id, status);

CREATE TABLE IF NOT EXISTS fc_conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    farmer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id INTEGER REFERENCES fc_products(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    last_message_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (farmer_id, buyer_id, product_id)
);

CREATE TABLE IF NOT EXISTS fc_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES fc_conversations(id) ON DELETE CASCADE,
    sender_id INTEGER,                    -- NULL for system messages
    kind TEXT NOT NULL DEFAULT 'text',    -- text | offer | system
    body TEXT NOT NULL DEFAULT '',
    price REAL,
    quantity REAL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    read_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_fc_messages_conv ON fc_messages(conversation_id, id);

CREATE TABLE IF NOT EXISTS fc_notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    link TEXT NOT NULL DEFAULT '',
    read_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_fc_notif_user ON fc_notifications(user_id, read_at);

CREATE TABLE IF NOT EXISTS fc_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reporter_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id INTEGER REFERENCES fc_products(id) ON DELETE SET NULL,
    reason TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',      -- open | resolved
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS fc_searches (        -- a buyer's recent product searches
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    query TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS fc_reviews (          -- a buyer rates a farmer after a completed order
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL UNIQUE REFERENCES fc_orders(id) ON DELETE CASCADE,
    buyer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    farmer_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_fc_reviews_farmer ON fc_reviews(farmer_id);

CREATE TABLE IF NOT EXISTS otp_codes (           -- one-time passwords: stored only as a keyed hash, never in clear text
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    purpose TEXT NOT NULL,                        -- verify_email | verify_phone | reset_password
    target TEXT NOT NULL,                         -- the email address / phone the code was sent to
    code_hash TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    used INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_otp_user ON otp_codes(user_id, purpose, created_at);

CREATE TABLE IF NOT EXISTS security_log (        -- who did what (no passwords, no codes)
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    event TEXT NOT NULL,
    ip TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS farm_sales (          -- crops a farmer sold outside Farm Connect (local market, mandi, neighbour...)
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    sale_date TEXT NOT NULL,
    crop TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit TEXT NOT NULL DEFAULT 'kg',              -- kg | quintal | tonne
    price REAL NOT NULL,                          -- Rs per unit
    amount REAL NOT NULL,                         -- quantity x price
    place TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_farm_sales_user ON farm_sales(user_id, sale_date);

CREATE TABLE IF NOT EXISTS milk_log (            -- one row per milking / delivery
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    milk_date TEXT NOT NULL,
    shift TEXT NOT NULL DEFAULT 'morning',        -- morning | evening
    litres REAL NOT NULL,
    fat REAL,                                     -- fat %, may be unknown
    rate REAL NOT NULL,                           -- Rs per litre actually paid
    amount REAL NOT NULL,                         -- litres x rate
    dairy_name TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_milk_user ON milk_log(user_id, milk_date);

CREATE TABLE IF NOT EXISTS dairy_costs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    cost_date TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_dairy_costs_user ON dairy_costs(user_id, cost_date);

CREATE TABLE IF NOT EXISTS harvests (            -- how much of each crop the farm produced
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    crop TEXT NOT NULL,
    harvest_date TEXT NOT NULL,
    area_acre REAL,                               -- land harvested (optional, gives yield per acre)
    quantity_kg REAL NOT NULL,
    home_use_kg REAL NOT NULL DEFAULT 0,          -- kept for the family / seed / fodder
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_harvests_user ON harvests(user_id, harvest_date);

CREATE TABLE IF NOT EXISTS animals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tag TEXT NOT NULL,                            -- ear tag / name the farmer uses
    kind TEXT NOT NULL DEFAULT 'Cross-bred cow',
    breed TEXT NOT NULL DEFAULT '',
    dob TEXT,
    source TEXT NOT NULL DEFAULT 'born',          -- born | bought
    status TEXT NOT NULL DEFAULT 'active',        -- active | sold | died
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_animals_user ON animals(user_id, status);

CREATE TABLE IF NOT EXISTS animal_events (       -- vaccination, insemination, calving, treatment ...
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    animal_id INTEGER NOT NULL REFERENCES animals(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    event_date TEXT NOT NULL,
    next_due TEXT,                                -- next vaccination / expected calving date
    note TEXT NOT NULL DEFAULT '',
    reminded_on TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_animal_events ON animal_events(user_id, next_due);

CREATE TABLE IF NOT EXISTS cattle_trades (       -- animals bought (cost) or sold (income)
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    animal_id INTEGER REFERENCES animals(id) ON DELETE SET NULL,
    trade_date TEXT NOT NULL,
    kind TEXT NOT NULL,                           -- buy | sell
    amount REAL NOT NULL,
    party TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_cattle_trades ON cattle_trades(user_id, trade_date);

CREATE TABLE IF NOT EXISTS dairy_payments (      -- money the dairy / society actually paid the farmer
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pay_date TEXT NOT NULL,
    amount REAL NOT NULL,
    period_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS dairy_settings (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    rate_per_fat REAL,                            -- optional: Rs per litre for each 1% of fat (the dairy's own formula)
    dairy_name TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS price_alerts (        -- farmer price alerts on mandi prices (Rs per quintal)
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    crop TEXT NOT NULL,
    direction TEXT NOT NULL DEFAULT 'above',      -- above | below
    target_price REAL NOT NULL,
    state TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    last_triggered TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_price_alerts_user ON price_alerts(user_id, active);
"""

EXTRA_COLUMNS = {   # added to tables that already exist on older databases
    "fc_orders": {"delivered_qty": "REAL", "completed_at": "TEXT"},
    "fc_products": {"sold_qty": "REAL NOT NULL DEFAULT 0"},
    "milk_log": {"animal_id": "INTEGER"},
}


def migrate(conn):
    have = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
    for col, decl in USER_COLUMNS.items():
        if col not in have:
            conn.execute(f"ALTER TABLE users ADD COLUMN {col} {decl}")
    conn.executescript(SCHEMA)
    for table, cols in EXTRA_COLUMNS.items():
        have_t = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        for col, decl in cols.items():
            if col not in have_t:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")
