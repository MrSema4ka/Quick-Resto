from db_conn import get_connection


def process_stock_doc(branch_id: int, product_id: int, doc_type: str, qty: int, doc_date, comment: str):
    ...


def add_product(name: str, category: str, price: float, min_stock: int, unit: str, purchase_price: float):
    ...


def update_product(product_id: int, price: float, min_stock: int):
    ...


def set_product_stop_list(product_id: int, in_sale: bool):
    ...


def delete_product(product_id: int):
    ...