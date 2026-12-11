"""SQLite helpers: connection per request + schema."""
import sqlite3

from flask import g

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    crop TEXT NOT NULL,
    land_area REAL NOT NULL DEFAULT 0,
    seeds REAL NOT NULL DEFAULT 0,
    fertilizer REAL NOT NULL DEFAULT 0,
    pesticide REAL NOT NULL DEFAULT 0,
    labor REAL NOT NULL DEFAULT 0,
    irrigation REAL NOT NULL DEFAULT 0,
    equipment REAL NOT NULL DEFAULT 0,
    other REAL NOT NULL DEFAULT 0,
    expense_date TEXT NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_expenses_user ON expenses(user_id, expense_date);

-- Every live market price we fetch is stored, so we can compare a price with
-- the previous available update for the same crop / market.
CREATE TABLE IF NOT EXISTS price_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    commodity TEXT NOT NULL,
    variety TEXT NOT NULL DEFAULT '',
    state TEXT,
    district TEXT,
    market TEXT NOT NULL,
    arrival_date TEXT NOT NULL,
    min_price REAL,
    max_price REAL,
    modal_price REAL,
    fetched_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (commodity, variety, market, arrival_date)
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(config.DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    conn = sqlite3.connect(config.DATABASE)
    conn.executescript(SCHEMA)
    from farmconnect import schema as fc_schema   # Farm Connect adds columns to users + its own tables
    fc_schema.migrate(conn)
    conn.commit()
    conn.close()


def init_app(app):
    app.teardown_appcontext(close_db)
    init_db()
