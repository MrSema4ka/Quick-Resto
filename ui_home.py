import plotly.express as px
import streamlit as st
import db


def _get_stat(stats_df, status_name: str, col_name: str) -> int:
    rows = stats_df[stats_df["status"] == status_name]
    if rows.empty:
        return 0
    return int(rows[col_name].iloc[0])


def render_home(branch_id: int, branch_name: str) -> None:
    st.caption(f"Кофейня: {branch_name} | Дата данных: {db.last_date(branch_id)}")
    stats = db.today_stats(branch_id)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Выручка за день", f"{_get_stat(stats, 'Paid', 'total_sum')} ₸")
    c2.metric("Оплачено чеков", _get_stat(stats, "Paid", "checks_count"))
    c3.metric("Возвраты", _get_stat(stats, "Refund", "checks_count"))
    c4.metric("Отмены", _get_stat(stats, "Cancelled", "checks_count"))

    pay_df = db.today_payments(branch_id)
    if not pay_df.empty:
        st.dataframe(pay_df, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Топ 5 блюд")
        period_map = {"Сегодня": 1, "7 дней": 7, "30 дней": 30}
        period_label = st.selectbox("Период", list(period_map.keys()), index=1)
        top_df = db.top_products(branch_id, period_map[period_label])
        if not top_df.empty:
            fig_pie = px.pie(top_df, names="name", values="revenue", hole=0.5)
            st.plotly_chart(fig_pie, use_container_width=True)
            st.dataframe(top_df, use_container_width=True, hide_index=True)

    with col2:
        st.metric("Средний чек", f"{db.avg_check(branch_id)} ₸")
        st.subheader("Выручка по дням")
        rev_df = db.daily_revenue(branch_id)
        if not rev_df.empty:
            fig_bar = px.bar(rev_df, x="created_at", y="revenue")
            st.plotly_chart(fig_bar, use_container_width=True)