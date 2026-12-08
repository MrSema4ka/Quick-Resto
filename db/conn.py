import pandas as pd
import psycopg2

DB = {
    "host": "localhost",
    "port": 5432,
    "dbname": "coffee_admin_db",
    "user": "postgres",
    "password": "918273air",
    "client_encoding": "utf8",
}


def get_conn():
    return psycopg2.connect(**DB)


def df_query(sql, params=None):
    conn = get_conn()
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


def run_tx(sql, params=None, fetch_one=False):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        if fetch_one:
            row = cur.fetchone()
        else:
            row = None
        conn.commit()
        cur.close()
        return row
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def load_table(name):
    return df_query(f"SELECT * FROM {name};")