import streamlit as st
from src.ui.user import sales as sales_db

def render_sales(branch_id):
    c1, c2, c3, c4 = st.columns(4)
    status = c1.selectbox("Статус", ["All", "Paid", "Refund", "Cancelled"])
    payment = c2.selectbox("Оплата", ["All", "Card", "Cash", "Kaspi QR"])
    d_from = c3.date_input("С даты", value=None)
    d_to = c4.date_input("По дату", value=None)

    log_df = sales_db.sales_log(branch_id, status, payment, d_from, d_to)
    st.dataframe(log_df, use_container_width=True, hide_index=True)

def render_products(products):
    st.dataframe(products, use_container_width=True, hide_index=True)

def render_reports():
    st.subheader("Рейтинг точек")
    st.dataframe(sales_db.branches_rating(), use_container_width=True, hide_index=True)