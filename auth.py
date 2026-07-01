"""
auth.py — simple username/password auth with per-user salt (hashlib pbkdf2).
No external deps beyond stdlib, so it works even without internet access.
"""

import hashlib
import os
import binascii

from db import get_conn


def _hash_password(password: str, salt: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return binascii.hexlify(dk).decode("utf-8")


def register_user(username: str, password: str) -> tuple[bool, str]:
    username = username.strip()
    if not username or not password:
        return False, "Username ra password khali hunu hudaina."
    if len(password) < 4:
        return False, "Password kam se kam 4 character ko hunu paryo."

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cur.fetchone():
        conn.close()
        return False, "Yo username pahile nai existing cha."

    salt = os.urandom(16)
    pwd_hash = _hash_password(password, salt)
    cur.execute(
        "INSERT INTO users (username, password_hash, salt) VALUES (?, ?, ?)",
        (username, pwd_hash, binascii.hexlify(salt).decode("utf-8")),
    )
    conn.commit()
    conn.close()
    return True, "Registration successful! Aba login garnus."


def verify_user(username: str, password: str):
    """Returns (user_row or None, message)."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = ?", (username.strip(),))
    row = cur.fetchone()
    conn.close()

    if row is None:
        return None, "User bhetiena. Register garnus pahile."

    salt = binascii.unhexlify(row["salt"])
    pwd_hash = _hash_password(password, salt)
    if pwd_hash == row["password_hash"]:
        return row, "Login successful!"
    return None, "Password galat cha."
