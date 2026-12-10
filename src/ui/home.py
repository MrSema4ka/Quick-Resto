import pandas as pd
import plotly.express as px
import streamlit as st
from src.ui.user import sales as sales_db

def get_stat(df, status, col):
    if not isinstance(df, pd.DataFrame) or df.empty or "status" not in df.columns:
        return 0
    rows = df[df["status"] == status]
    if rows.empty or col not in rows.columns:
        return 0
    val = rows[col].iloc[0]
    if val is None or pd.isna(val):
        return 0
    return int(val)

def render_home(branch_id):
    st.caption(f"Дата данных: {sales_db.last_date(branch_id)}")
    stats = sales_db.today_stats(branch_id)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Выручка за день", f"{get_stat(stats, 'Paid', 'total_sum')} ₸")
    c2.metric("Оплачено чеков", get_stat(stats, "Paid", "checks_count"))
    c3.metric("Возвраты", get_stat(stats, "Refund", "checks_count"))
    c4.metric("Отмены", get_stat(stats, "Cancelled", "checks_count"))

    pay_df = sales_db.today_payments(branch_id)
    if not pay_df.empty:
        st.dataframe(pay_df, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Топ 5 блюд")
        periods = {"Сегодня": 1, "7 дней": 7, "30 дней": 30}
        p_label = st.selectbox("Период", list(periods.keys()), index=1)
        top_df = sales_db.top_products(branch_id, periods[p_label])
        if not top_df.empty:
            fig_pie = px.pie(top_df, names="name", values="revenue", hole=0.5)
            st.plotly_chart(fig_pie, use_container_width=True)
            st.dataframe(top_df, use_container_width=True, hide_index=True)

    with col2:
        st.metric("Средний чек", f"{sales_db.avg_check(branch_id)} ₸")
        st.subheader("Выручка по дням")
        rev_df = sales_db.daily_revenue(branch_id)
        if not rev_df.empty:
            fig_bar = px.bar(rev_df, x="created_at", y="revenue")
            st.plotly_chart(fig_bar, use_container_width=True)