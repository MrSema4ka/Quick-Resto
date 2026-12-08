import pandas as pd
from db_conn import get_connection


def last_date(branch_id: int):
    ...


def today_stats(branch_id: int) -> pd.DataFrame:
    ...


def today_payments(branch_id: int) -> pd.DataFrame:
    ...


def top_products(branch_id: int, days: int) -> pd.DataFrame:
    ...


def avg_check(branch_id: int):
    ...


def daily_revenue(branch_id: int) -> pd.DataFrame:
    ...


def sales_log(branch_id: int, status: str, payment: str, date_from, date_to) -> pd.DataFrame:
    ...


def branches_rating() -> pd.DataFrame:
    ...