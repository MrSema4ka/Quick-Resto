import hashlib
import os
from src.db.conn import df_query, run_tx

ALLOWED_ROLES = {"admin", "user", "ban"}


def hash_pw(password, salt=None):
    if not password:
        raise ValueError("Пароль не может быть пустым")
    if salt is None:
        salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    ).hex()
    return f"{salt}${digest}"


def verify_pw(password, stored_hash):
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    return hash_pw(password, salt=salt) == stored_hash


def register_user(username, password, role="user"):
    name = (username or "").strip()

    if len(name) < 3 or len(password) < 4:
        raise ValueError("Логин должен быть >= 3 символов, пароль >= 4")

    if role not in ALLOWED_ROLES:
        raise ValueError(f"Недопустимая роль: {role}")

    existing = df_query("SELECT id FROM users WHERE username = %s;", (name,))
    if not existing.empty:
        raise ValueError("Логин уже занят")

    row = run_tx(
        """
        INSERT INTO users (username, password_hash, role)
        VALUES (%s, %s, %s)
        RETURNING id, username, role;
        """,
        (name, hash_pw(password), role),
        fetch_one=True,
    )

    return {
        "id": int(row[0]),
        "username": row[1],
        "role": row[2],
    }


def login_user(login, password, conn=None):
    name = (login or "").strip()
    if not name or not password:
        return None, "Введите логин и пароль"

    df = df_query(
        "SELECT id, username, password_hash, role FROM users WHERE username = %s;",
        (name,),
    )

    if df.empty:
        return None, "Неверный логин или пароль"

    row = df.iloc[0]
    if not verify_pw(password, row["password_hash"]):
        return None, "Неверный логин или пароль"

    if row["role"] == "ban":
        return None, "Аккаунт заблокирован"

    return {
        "id": int(row["id"]),
        "username": row["username"],
        "role": row["role"],
    }, "Вход выполнен"


def list_users():
    return df_query("SELECT id, username, role, created_at FROM users ORDER BY id;")


def set_user_role(user_id, role, actor_id=None):
    if role not in ALLOWED_ROLES:
        raise ValueError(f"Недопустимая роль: {role}")

    if actor_id is not None and int(user_id) == int(actor_id) and role == "ban":
        raise ValueError("Нельзя заблокировать собственный аккаунт")

    run_tx(
        "UPDATE users SET role = %s WHERE id = %s;",
        (role, int(user_id)),
    )


def ban_user(user_id, actor_id=None):
    set_user_role(user_id, "ban", actor_id=actor_id)


def unban_user(user_id, role="user"):
    if role == "ban":
        role = "user"
    set_user_role(user_id, role)