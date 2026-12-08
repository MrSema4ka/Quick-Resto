import pandas as pd
import psycopg2


def get_connection():
    return psycopg2.connect(
        host="localhost",
        port=5432,
        dbname="quick_resto",
        user="postgres",
        password="918273air",
    )


def load_table(table_name: str) -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql(f"SELECT * FROM {table_name}", conn)