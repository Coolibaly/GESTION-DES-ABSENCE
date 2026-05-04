import base64
import hashlib
import hmac
import os
from functools import wraps
from flask import session, jsonify, g
from db import get_conn

ITERATIONS = 120_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return "pbkdf2_sha256${}${}${}".format(
        ITERATIONS,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt_b64, digest_b64 = stored.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iters = int(iters)
        salt = base64.b64decode(salt_b64.encode("ascii"))
        expected = base64.b64decode(digest_b64.encode("ascii"))
        test = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iters)
        return hmac.compare_digest(expected, test)
    except Exception:
        return False


def load_current_user():
    user_id = session.get("user_id")
    if not user_id:
        g.current_user = None
        return None

    conn = get_conn()
    try:
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            g.current_user = None
            return None

        roles = conn.execute("""
            SELECT r.code
            FROM roles r
            JOIN user_roles ur ON ur.role_id = r.id
            WHERE ur.user_id = ?
        """, (user_id,)).fetchall()

        perms = conn.execute("""
            SELECT DISTINCT p.code
            FROM permissions p
            JOIN role_permissions rp ON rp.permission_id = p.id
            JOIN user_roles ur ON ur.role_id = rp.role_id
            WHERE ur.user_id = ?
        """, (user_id,)).fetchall()

        g.current_user = {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "first_name": user["first_name"],
            "last_name": user["last_name"],
            "status": user["status"],
            "roles": [r["code"] for r in roles],
            "permissions": [p["code"] for p in perms],
        }
        return g.current_user
    finally:
        conn.close()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not getattr(g, "current_user", None):
            return jsonify({"error": "Authentification requise"}), 401
        return fn(*args, **kwargs)
    return wrapper


def permission_required(*required):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if not user:
                return jsonify({"error": "Authentification requise"}), 401
            if "super_admin" in user.get("roles", []):
                return fn(*args, **kwargs)
            perms = set(user.get("permissions", []))
            if not all(p in perms for p in required):
                return jsonify({"error": "Accès refusé"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
