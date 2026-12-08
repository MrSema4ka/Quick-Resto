import psycopg2
from db.conn import get_conn, run_tx


def process_stock_doc(branch_id, product_id, doc_type, amount, doc_date, comment=""):
    doc_type = doc_type.upper()
    if doc_type not in ("IN", "OUT") or amount <= 0:
        raise ValueError("Нужен тип IN/OUT и количество больше 0")

    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, amount FROM branch_stock WHERE branch_id = %s AND product_id = %s FOR UPDATE;",
            (branch_id, product_id),
        )
        row = cur.fetchone()
        if row:
            current_qty = row[1]
        else:
            current_qty = 0

        if doc_type == "IN":
            new_qty = current_qty + amount
        else:
            if current_qty < amount:
                raise ValueError(f"Мало остатка: есть {current_qty}, нужно {amount}")
            new_qty = current_qty - amount

        if row is None:
            cur.execute(
                "INSERT INTO branch_stock (branch_id, product_id, amount) VALUES (%s, %s, %s);",
                (branch_id, product_id, new_qty),
            )
        else:
            cur.execute(
                "UPDATE branch_stock SET amount = %s WHERE id = %s;",
                (new_qty, row[0]),
            )

        cur.execute(
            """
            INSERT INTO stock_documents (branch_id, product_id, doc_type, amount, doc_date, comment)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id;
            """,
            (branch_id, product_id, doc_type, amount, doc_date, comment),
        )
        doc_id = cur.fetchone()[0]

        conn.commit()
        cur.close()
        return {"doc_id": doc_id, "new_amount": new_qty}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def add_product(name, category, sale_price, min_stock, unit="шт", purchase_price=0.0):
    if not name.strip():
        raise ValueError("Введите название")
    row = run_tx(
        """
        INSERT INTO products (name, category, sale_price, min_stock, unit, purchase_price)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id;
        """,
        (name.strip(), category.strip(), sale_price, min_stock, unit.strip() or "шт", purchase_price),
        fetch_one=True,
    )
    return row[0]


def update_product(product_id, sale_price, min_stock):
    run_tx(
        "UPDATE products SET sale_price = %s, min_stock = %s WHERE id = %s;",
        (sale_price, min_stock, product_id),
    )


def set_product_stop_list(product_id, is_available):
    run_tx("UPDATE products SET is_available = %s WHERE id = %s;", (is_available, product_id))


def delete_product(product_id):
    try:
        run_tx("DELETE FROM products WHERE id = %s;", (product_id,))
    except psycopg2.errors.ForeignKeyViolation as e:
        raise ValueError("Нельзя удалить товар, который уже есть в продажах или складе.") from e