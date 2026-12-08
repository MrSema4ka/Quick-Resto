from db_conn import get_connection, load_table
from db_auth import login_user, register_user, list_users, set_user_role
from db_sales import (
    last_date,
    today_stats,
    today_payments,
    top_products,
    avg_check,
    daily_revenue,
    sales_log,
    branches_rating,
)
from db_inventory import (
    process_stock_doc,
    add_product,
    update_product,
    set_product_stop_list,
    delete_product,
)