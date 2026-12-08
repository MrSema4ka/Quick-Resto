import pandas as pd
from db_conn import get_connection


def login_user(username: str, password: str):
    ...


def register_user(username: str, password: str):
    ...


def list_users() -> pd.DataFrame:
    ...


def set_user_role(user_id: int, role: str):
    ...