import streamlit as st
from src.ui.user import auth as auth_db
from src.db import conn as db_conn
from src.ui.admin import render_admin
from src.ui.home import render_home
from src.ui.sales import render_products, render_reports, render_sales
from src.ui.user.stock import render_stock

st.set_page_config(page_title="Quick Resto", layout="wide")

if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "Главная"

st.sidebar.title("Quick Resto")
user = st.session_state.user

if user is None:
    mode = st.sidebar.radio("Аккаунт", ["Вход", "Регистрация"], horizontal=True)
    with st.sidebar.form("auth_form"):
        username = st.text_input("Логин")
        password = st.text_input("Пароль", type="password")
        if mode == "Вход":
            btn_text = "Войти"
        else:
            btn_text = "Создать"

        if st.form_submit_button(btn_text, use_container_width=True):
            try:
                if mode == "Вход":
                    logged = auth_db.login_user(username, password)
                else:
                    logged = auth_db.register_user(username, password)

                if logged:
                    st.session_state.user = logged
                    st.rerun()
                else:
                    st.sidebar.error("Неверный логин или пароль")
            except Exception as e:
                st.sidebar.error(str(e))
else:
    st.sidebar.success(user["username"])
    if st.sidebar.button("Выйти", use_container_width=True):
        st.session_state.user = None
        st.session_state.page = "Главная"
        st.rerun()

st.sidebar.divider()

branches = db_conn.load_table("branches")
products = db_conn.load_table("products")
stock = db_conn.load_table("branch_stock")
docs = db_conn.load_table("stock_documents")

branch_names = dict(zip(branches["id"], branches["name"]))
product_names = dict(zip(products["id"], products["name"]))
branch_id = int(st.sidebar.selectbox("Кофейня", branches["id"], format_func=lambda x: branch_names[x]))

pages = ["Главная", "Продажи", "Номенклатура", "Складские документы", "Отчёты"]
if user is not None and user["role"] == "admin":
    pages.append("Админ-панель")

if st.session_state.page not in pages:
    st.session_state.page = "Главная"

for p in pages:
    if st.session_state.page == p:
        btn_type = "primary"
    else:
        btn_type = "secondary"
    if st.sidebar.button(p, use_container_width=True, type=btn_type):
        st.session_state.page = p
        st.rerun()

page = st.session_state.page
st.title(f"Quick Resto — {page}")
st.caption(f"Кофейня: {branch_names[branch_id]}")

if page == "Главная":
    render_home(branch_id)
elif page == "Продажи":
    render_sales(branch_id)
elif page == "Номенклатура":
    render_products(products)
elif page == "Складские документы":
    render_stock(branch_id, user, products, product_names, stock, docs)
elif page == "Отчёты":
    render_reports()
elif page == "Админ-панель":
    render_admin(products, product_names)
    