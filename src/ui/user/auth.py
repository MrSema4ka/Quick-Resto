import hashlib
import os
from src.db.conn import df_query, run_tx

def hash_pw(password, salt=None):

    if salt is None:

        salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()

    return f"{salt}${digest}"

def register_user(username, password, role="user"):

    name = username.strip()

    if len(name) < 3 or len(password) < 4:
        raise ValueError("Логин >= 3 символов, пароль >= 4")

    existing = df_query("SELECT id FROM users WHERE username = %s;", (name,))

    if not existing.empty:
        raise ValueError("Логин занят")

    row = run_tx(
        "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) RETURNING id, username, role;",
        (name, hash_pw(password), role),
        fetch_one=True,
    )

    return {"id": row[0], "username": row[1], "role": row[2]}

def login_user(username, password):
    df = df_query("SELECT id, username, password_hash, role FROM users WHERE username = %s;", (username.strip(),))
    if df.empty:
        
        return None

    salt, expected = df["password_hash"].iloc[0].split("$", 1)
    actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    if actual != expected:
        return None

    return {
        "id": int(df["id"].iloc[0]),
        "username": df["username"].iloc[0],
        "role": df["role"].iloc[0],
    }

def list_users():
    return df_query("SELECT id, username, role, created_at FROM users ORDER BY id;")

def set_user_role(user_id, role):
    run_tx("UPDATE users SET role = %s WHERE id = %s;", (role, user_id))