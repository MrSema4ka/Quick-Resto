import pandas as pd
from db.conn import df_query


def last_date(branch_id):
    df = df_query("SELECT MAX(created_at) AS d FROM sales WHERE branch_id = %s;", (branch_id,))
    if df.empty:
        return None
    return df["d"].iloc[0]


def today_stats(branch_id):
    d = last_date(branch_id)
    if d is None or pd.isna(d):
        return pd.DataFrame(columns=["status", "checks_count", "total_sum"])

    sql = """
        SELECT status, COUNT(*) AS checks_count, COALESCE(SUM(total_amount), 0) AS total_sum
        FROM sales
        WHERE branch_id = %s AND created_at = %s
        GROUP BY status;
    """
    return df_query(sql, (branch_id, d))


def today_payments(branch_id):
    d = last_date(branch_id)
    if d is None or pd.isna(d):
        return pd.DataFrame(columns=["payment_method", "count", "amount"])

    sql = """
        SELECT payment_method, COUNT(*) AS count, SUM(total_amount) AS amount
        FROM sales
        WHERE branch_id = %s AND created_at = %s AND status = 'Paid'
        GROUP BY payment_method;
    """
    return df_query(sql, (branch_id, d))


def top_products(branch_id, days=7):
    d = last_date(branch_id)
    if d is None or pd.isna(d):
        return pd.DataFrame(columns=["name", "sold_qty", "revenue", "percent"])

    sql = """
        SELECT p.name, SUM(si.amount) AS sold_qty, SUM(si.line_total) AS revenue
        FROM sale_items si
        JOIN sales s ON s.id = si.sale_id
        JOIN products p ON p.id = si.product_id
        WHERE s.branch_id = %s AND s.status = 'Paid' AND s.created_at >= %s::date - (%s - 1)
        GROUP BY p.name
        ORDER BY revenue DESC
        LIMIT 5;
    """
    df = df_query(sql, (branch_id, d, days))
    if df.empty:
        df["percent"] = []
        return df

    total = df["revenue"].sum()
    if total > 0:
        df["percent"] = (df["revenue"] / total * 100).round(1)
    else:
        df["percent"] = 0
    return df


def avg_check(branch_id):
    sql = "SELECT COALESCE(AVG(total_amount), 0) AS v FROM sales WHERE branch_id = %s AND status = 'Paid';"
    df = df_query(sql, (branch_id,))
    if df.empty or df["v"].iloc[0] is None or pd.isna(df["v"].iloc[0]):
        return 0.0
    return round(float(df["v"].iloc[0]), 2)


def daily_revenue(branch_id):
    sql = """
        SELECT created_at, SUM(total_amount) AS revenue
        FROM sales
        WHERE branch_id = %s AND status = 'Paid'
        GROUP BY created_at
        ORDER BY created_at;
    """
    return df_query(sql, (branch_id,))


def sales_log(branch_id, status="All", payment="All", d_from=None, d_to=None):
    sql = "SELECT created_at, payment_method, status, total_amount FROM sales WHERE branch_id = %s"
    params = [branch_id]

    if status != "All":
        sql += " AND status = %s"
        params.append(status)
    if payment != "All":
        sql += " AND payment_method = %s"
        params.append(payment)
    if d_from:
        sql += " AND created_at >= %s"
        params.append(d_from)
    if d_to:
        sql += " AND created_at <= %s"
        params.append(d_to)

    sql += " ORDER BY created_at DESC, id DESC;"
    return df_query(sql, params)


def branches_rating():
    sql = """
        SELECT b.name AS branch_name,
               COALESCE(s.revenue, 0) AS revenue,
               COALESCE(s.avg_check, 0) AS avg_check,
               COALESCE(s.paid_checks, 0) AS paid_checks,
               COALESCE(w.write_offs_qty, 0) AS write_offs_qty
        FROM branches b
        LEFT JOIN (
            SELECT branch_id, SUM(total_amount) AS revenue,
                   ROUND(AVG(total_amount)::numeric, 2) AS avg_check,
                   COUNT(*) AS paid_checks
            FROM sales WHERE status = 'Paid' GROUP BY branch_id
        ) s ON s.branch_id = b.id
        LEFT JOIN (
            SELECT branch_id, SUM(amount) AS write_offs_qty
            FROM stock_documents WHERE doc_type = 'OUT' GROUP BY branch_id
        ) w ON w.branch_id = b.id
        ORDER BY revenue DESC;
    """
    return df_query(sql)