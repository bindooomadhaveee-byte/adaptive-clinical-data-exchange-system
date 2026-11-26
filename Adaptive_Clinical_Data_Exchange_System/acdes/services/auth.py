import secrets
from functools import wraps
from flask import request, jsonify, g
from config import ADMIN_KEY
from database import get_db


def create_facility(name):
    key = secrets.token_urlsafe(24)
    with get_db() as conn:
        cur = conn.execute("INSERT INTO facilities (name, api_key) VALUES (?,?)", (name, key))
        return cur.lastrowid, key


def require_facility(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        key = request.headers.get("X-API-Key", "")
        with get_db() as conn:
            row = conn.execute("SELECT id, name FROM facilities WHERE api_key=?", (key,)).fetchone()
        if not row:
            return jsonify(error="Invalid or missing X-API-Key"), 401
        g.facility = dict(row)
        return fn(*a, **kw)
    return wrapper


def require_admin(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if request.headers.get("X-Admin-Key") != ADMIN_KEY:
            return jsonify(error="Admin key required (X-Admin-Key)"), 403
        return fn(*a, **kw)
    return wrapper
