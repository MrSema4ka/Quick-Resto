import hashlib
import os
import pandas as pd
import psycopg2

DB = {
    "host": "localhost",
    "port": 5432,
    "dbname": "coffee_admin_db",
    "user": "postgres",
    "password": "918273air",
}


def df_query(sql: str, params=None) -> pd.DataFrame:
    with psycopg2.connect(**DB) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def run_tx(sql: str, params=None, one: bool = False):
    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            res = cur.fetchone() if one else None
        conn.commit()
        return res
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def load_table(name: str) -> pd.DataFrame:
    return df_query(f"SELECT * FROM {name};")


def last_date(branch_id: int):
    return df_query("SELECT MAX(created_at) AS d FROM sales WHERE branch_id = %s;", (branch_id,))["d"].iloc[0]


def today_stats(branch_id: int) -> pd.DataFrame:
    return df_query(
        """
        SELECT status, COUNT(*) AS checks_count, COALESCE(SUM(total_amount), 0) AS total_sum
        FROM sales WHERE branch_id = %s AND created_at = %s GROUP BY status;
        """,
        (branch_id, last_date(branch_id)),
    )


def today_payments(branch_id: int) -> pd.DataFrame:
    return df_query(
        """
        SELECT payment_method, COUNT(*) AS count, SUM(total_amount) AS amount
        FROM sales WHERE branch_id = %s AND created_at = %s AND status = 'Paid'
        GROUP BY payment_method;
        """,
        (branch_id, last_date(branch_id)),
    )


def top_products(branch_id: int, days: int = 7) -> pd.DataFrame:
    df = df_query(
        """
        SELECT p.name, SUM(si.amount) AS sold_qty, SUM(si.line_total) AS revenue
        FROM sale_items si
        JOIN sales s ON s.id = si.sale_id
        JOIN products p ON p.id = si.product_id
        WHERE s.branch_id = %s AND s.status = 'Paid' AND s.created_at >= %s::date - (%s - 1)
        GROUP BY p.name ORDER BY revenue DESC LIMIT 5;
        """,
        (branch_id, last_date(branch_id), days),
    )
    total = df["revenue"].sum()
    df["percent"] = (df["revenue"] / total * 100).round(1) if total > 0 else 0
    return df


def avg_check(branch_id: int) -> float:
    val = df_query(
        "SELECT COALESCE(AVG(total_amount), 0) AS v FROM sales WHERE branch_id = %s AND status = 'Paid';",
        (branch_id,),
    )["v"].iloc[0]
    return round(float(val), 2)


def daily_revenue(branch_id: int) -> pd.DataFrame:
    return df_query(
        """
        SELECT created_at, SUM(total_amount) AS revenue
        FROM sales WHERE branch_id = %s AND status = 'Paid'
        GROUP BY created_at ORDER BY created_at;
        """,
        (branch_id,),
    )


def process_stock_doc(branch_id: int, product_id: int, doc_type: str, amount: int, doc_date, comment: str = ""):
    doc_type = doc_type.upper()
    if doc_type not in ("IN", "OUT") or amount <= 0:
        raise ValueError("Нужен тип IN/OUT и количество > 0")

    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, amount FROM branch_stock WHERE branch_id = %s AND product_id = %s FOR UPDATE;",
                (branch_id, product_id),
            )
            row = cur.fetchone()
            cur_qty = row[1] if row else 0
            if doc_type == "OUT" and cur_qty < amount:
                raise ValueError(f"Мало остатка: есть {cur_qty}, нужно {amount}")

            new_qty = cur_qty + amount if doc_type == "IN" else cur_qty - amount
            if row is None:
                cur.execute(
                    "INSERT INTO branch_stock (branch_id, product_id, amount) VALUES (%s, %s, %s);",
                    (branch_id, product_id, new_qty),
                )
            else:
                cur.execute("UPDATE branch_stock SET amount = %s WHERE id = %s;", (new_qty, row[0]))

            cur.execute(
                """
                INSERT INTO stock_documents (branch_id, product_id, doc_type, amount, doc_date, comment)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;
                """,
                (branch_id, product_id, doc_type, amount, doc_date, comment),
            )
            doc_id = cur.fetchone()[0]
        conn.commit()
        return {"doc_id": doc_id, "new_amount": new_qty}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def sales_log(branch_id: int, status="All", payment="All", d_from=None, d_to=None) -> pd.DataFrame:
    sql = """
        SELECT s.created_at,
               s.payment_method, s.status, s.total_amount
        FROM sales s JOIN branches b ON b.id = s.branch_id
        WHERE s.branch_id = %s
    """
    params = [branch_id]
    for cond, val in [(" AND s.status = %s", status), (" AND s.payment_method = %s", payment)]:
        if val != "All":
            sql += cond
            params.append(val)
    if d_from:
        sql += " AND s.created_at >= %s"
        params.append(d_from)
    if d_to:
        sql += " AND s.created_at <= %s"
        params.append(d_to)
    return df_query(sql + " ORDER BY s.created_at DESC, s.id DESC;", params)


def branches_rating() -> pd.DataFrame:
    return df_query(
        """
        SELECT b.id AS branch_id, b.name AS branch_name,
               COALESCE(s.revenue, 0) AS revenue, COALESCE(s.avg_check, 0) AS avg_check,
               COALESCE(s.paid_checks, 0) AS paid_checks, COALESCE(w.write_offs_qty, 0) AS write_offs_qty
        FROM branches b
        LEFT JOIN (
            SELECT branch_id, SUM(total_amount) AS revenue,
                   ROUND(AVG(total_amount)::numeric, 2) AS avg_check, COUNT(*) AS paid_checks
            FROM sales WHERE status = 'Paid' GROUP BY branch_id
        ) s ON s.branch_id = b.id
        LEFT JOIN (
            SELECT branch_id, SUM(amount) AS write_offs_qty
            FROM stock_documents WHERE doc_type = 'OUT' GROUP BY branch_id
        ) w ON w.branch_id = b.id
        ORDER BY revenue DESC;
        """
    )


def add_product(
    name: str,
    category: str,
    sale_price: float,
    min_stock: int,
    unit: str = "шт",
    purchase_price: float = 0.0,
):
    if not name.strip():
        raise ValueError("Введите название")
    return run_tx(
        """
        INSERT INTO products (name, category, sale_price, min_stock, unit, purchase_price)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id;
        """,
        (name.strip(), category.strip(), sale_price, min_stock, unit.strip() or "шт", purchase_price),
        one=True,
    )[0]


def update_product(product_id: int, price: float, min_stock: int):
    run_tx("UPDATE products SET price = %s, min_stock = %s WHERE id = %s;", (price, min_stock, product_id))

def set_product_stop_list(product_id: int, is_available: bool):
    run_tx(
        "UPDATE products SET is_available = %s WHERE id = %s;",
        (is_available, product_id),
    )


def delete_product(product_id: int):
    try:
        run_tx("DELETE FROM products WHERE id = %s;", (product_id,))
    except psycopg2.errors.ForeignKeyViolation as e:
        raise ValueError(
            "Нельзя удалить блюдо, которое уже есть в продажах или складе. Лучше поставь его в стоп-лист."
        ) from e

def hash_pw(password: str, salt: str | None = None) -> str:
    salt = salt or os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${digest}"


def register_user(username: str, password: str, role: str = "user") -> dict:
    name = username.strip()
    if len(name) < 3 or len(password) < 4:
        raise ValueError("Логин >= 3 символов, пароль >= 4")
    if not df_query("SELECT id FROM users WHERE username = %s;", (name,)).empty:
        raise ValueError("Логин занят")
    row = run_tx(
        "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) RETURNING id, username, role;",
        (name, hash_pw(password), role),
        one=True,
    )
    return {"id": row[0], "username": row[1], "role": row[2]}


def login_user(username: str, password: str) -> dict | None:
    df = df_query("SELECT id, username, password_hash, role FROM users WHERE username = %s;", (username.strip(),))
    if df.empty:
        return None
    salt, expected = df["password_hash"].iloc[0].split("$", 1)
    if hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex() != expected:
        return None
    return {"id": int(df["id"].iloc[0]), "username": df["username"].iloc[0], "role": df["role"].iloc[0]}


def list_users() -> pd.DataFrame:
    return df_query("SELECT id, username, role, created_at FROM users ORDER BY id;")


def set_user_role(user_id: int, role: str):
    run_tx("UPDATE users SET role = %s WHERE id = %s;", (role, user_id))