import sqlite3
from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS facilities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    api_key TEXT NOT NULL UNIQUE,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS records (
    patient_id TEXT PRIMARY KEY,
    owner_facility INTEGER NOT NULL,
    data TEXT NOT NULL,
    source_format TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_facility) REFERENCES facilities(id)
);
CREATE TABLE IF NOT EXISTS consents (
    patient_id TEXT NOT NULL,
    facility_id INTEGER NOT NULL,
    granted INTEGER NOT NULL,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (patient_id, facility_id)
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    facility_id INTEGER,
    action TEXT NOT NULL,
    patient_id TEXT,
    outcome TEXT NOT NULL,
    detail TEXT,
    timestamp TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(SCHEMA)
