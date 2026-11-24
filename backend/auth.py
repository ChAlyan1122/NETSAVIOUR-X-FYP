"""Local single-administrator sessions, stored as digests to avoid persisting bearer tokens."""
import hashlib
import hmac
import os
import secrets
import time

from fastapi import HTTPException

from .db import transaction, utc_stamp


COOKIE = "netsaviour_session"
SESSION_SECONDS = 12 * 3600
ROUNDS = 600_000


def _hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ROUNDS).hex()


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def user_id(request, db):
    token = request.cookies.get(COOKIE, "")
    if len(token) != 43:
        return None
    row = db.execute(
        "SELECT user_id FROM sessions WHERE token_hash=? AND expires_at>?",
        (_token_hash(token), int(time.time())),
    ).fetchone()
    return row["user_id"] if row else None


def _issue(db, response, uid):
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    db.execute("DELETE FROM sessions WHERE expires_at<=?", (now,))
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (_token_hash(token), uid, now + SESSION_SECONDS))
    response.set_cookie(
        COOKIE, token, httponly=True, samesite="strict", path="/", max_age=SESSION_SECONDS,
        secure=os.getenv("NETSAVIOUR_SECURE_COOKIE", "").lower() in {"1", "true"},
    )


def setup(db, response, username, password):
    with transaction(db, write=True):
        if db.execute("SELECT 1 FROM users").fetchone():
            raise HTTPException(409, "An administrator is already configured.")
        salt = secrets.token_bytes(16)
        uid = db.execute(
            "INSERT INTO users(username,password_hash,created_at) VALUES(?,?,?)",
            (username, salt.hex() + "." + _hash_password(password, salt), utc_stamp()),
        ).lastrowid
        _issue(db, response, uid)


def login(db, response, username, password):
    now = int(time.time())
    with transaction(db, write=True):
        db.execute("DELETE FROM login_failures WHERE occurred<=?", (now - 300,))
        if db.execute("SELECT COUNT(*) FROM login_failures").fetchone()[0] >= 10:
            raise HTTPException(429, "Too many login attempts. Try again in five minutes.")
        row = db.execute("SELECT id,password_hash FROM users WHERE username=?", (username,)).fetchone()
        salt, digest = row["password_hash"].split(".") if row else ("00" * 16, "00" * 32)
        verified = hmac.compare_digest(_hash_password(password, bytes.fromhex(salt)), digest)
        if row and verified:
            _issue(db, response, row["id"])
            db.execute("DELETE FROM login_failures")
            return
        db.execute("INSERT INTO login_failures VALUES(?)", (now,))
    raise HTTPException(401, "Username or password is incorrect.")


def logout(db, request, response):
    with transaction(db, write=True):
        db.execute("DELETE FROM sessions WHERE token_hash=?", (_token_hash(request.cookies.get(COOKIE, "")),))
    response.delete_cookie(COOKIE, path="/", httponly=True, samesite="strict")
