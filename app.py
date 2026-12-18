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

if st.session_state.user is not None and not isinstance(st.session_state.user, dict):
    st.session_state.user = None

st.sidebar.title("Quick Resto")
user = st.session_state.user

if user is None:
    mode = st.sidebar.radio("Аккаунт", ["Вход", "Регистрация"], horizontal=True)
    with st.sidebar.form("auth_form"):
        username = st.text_input("Логин")
        password = st.text_input("Пароль", type="password")
        btn_text = "Войти" if mode == "Вход" else "Создать"

        if st.form_submit_button(btn_text, use_container_width=True):
            try:
                if mode == "Вход":
                    logged_user, message = auth_db.login_user(username, password)
                    if logged_user:
                        st.session_state.user = logged_user
                        st.rerun()
                    else:
                        st.sidebar.error(message)
                else:
                    created_user = auth_db.register_user(username, password)
                    if isinstance(created_user, tuple):
                        created_user = created_user[0]
                    st.session_state.user = created_user
                    st.rerun()
            except Exception as e:
                st.sidebar.error(str(e))
else:
    st.sidebar.success(user["username"])
    if st.sidebar.button("Выйти", use_container_width=True):
        st.session_state.user = None
        st.session_state.page = "Главная"
        st.rerun()

if user is not None:
    users_df = auth_db.list_users()
    current_row = users_df[users_df["id"] == int(user["id"])]

    if current_row.empty or current_row.iloc[0]["role"] == "ban":
        st.session_state.user = None
        st.error("Ваш аккаунт заблокирован. Доступ к системе закрыт.")
        st.stop()

if st.session_state.user is None:
    st.info("Войдите или зарегистрируйтесь в боковом меню, чтобы открыть Quick Resto.")
    st.stop()

user = st.session_state.user

st.sidebar.divider()

branches = db_conn.load_table("branches")
products = db_conn.load_table("products")
stock = db_conn.load_table("branch_stock")
docs = db_conn.load_table("stock_documents")

branch_names = dict(zip(branches["id"], branches["name"]))
product_names = dict(zip(products["id"], products["name"]))
branch_id = int(
    st.sidebar.selectbox(
        "Кофейня",
        branches["id"],
        format_func=lambda x: branch_names[x],
    )
)

pages = ["Главная", "Продажи", "Номенклатура", "Складские документы", "Отчёты"]
if isinstance(user, dict) and user.get("role") == "admin":
    pages.append("Админ-панель")

if st.session_state.page not in pages:
    st.session_state.page = "Главная"

for p in pages:
    btn_type = "primary" if st.session_state.page == p else "secondary"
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
    render_admin(
    products,
    product_names,
    current_user_id=user["id"],
    user_role=user["role"],
)