from datetime import date
import plotly.express as px
import streamlit as st
import db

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
        btn_text = "Войти" if mode == "Вход" else "Создать"
        if st.form_submit_button(btn_text, use_container_width=True):
            try:
                if mode == "Вход":
                    logged = db.login_user(username, password)
                else:
                    logged = db.register_user(username, password)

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

branches = db.load_table("branches")
products = db.load_table("products")
stock = db.load_table("branch_stock")
docs = db.load_table("stock_documents")

branch_names = dict(zip(branches["id"], branches["name"]))
product_names = dict(zip(products["id"], products["name"]))

branch_id = int(
    st.sidebar.selectbox("Кофейня", branches["id"], format_func=lambda x: branch_names[x])
)

is_admin = user is not None and user["role"] == "admin"
pages = ["Главная", "Продажи", "Номенклатура", "Складские документы", "Отчёты"]
if is_admin:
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


def get_stat(stats_df, status_name, col_name):
    rows = stats_df[stats_df["status"] == status_name]
    if rows.empty:
        return 0
    return int(rows[col_name].iloc[0])


if page == "Главная":
    st.caption(f"Дата данных: {db.last_date(branch_id)}")
    stats = db.today_stats(branch_id)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Выручка за день", f"{get_stat(stats, 'Paid', 'total_sum')} ₸")
    c2.metric("Оплачено чеков", get_stat(stats, "Paid", "checks_count"))
    c3.metric("Возвраты", get_stat(stats, "Refund", "checks_count"))
    c4.metric("Отмены", get_stat(stats, "Cancelled", "checks_count"))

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

elif page == "Продажи":
    c1, c2, c3, c4 = st.columns(4)
    status_filter = c1.selectbox("Статус", ["All", "Paid", "Refund", "Cancelled"])
    payment_filter = c2.selectbox("Оплата", ["All", "Card", "Cash", "Kaspi QR"])
    date_from = c3.date_input("С даты", value=None)
    date_to = c4.date_input("По дату", value=None)

    log_df = db.sales_log(branch_id, status_filter, payment_filter, date_from, date_to)
    st.dataframe(log_df, use_container_width=True, hide_index=True)

elif page == "Номенклатура":
    st.dataframe(products, use_container_width=True, hide_index=True)

elif page == "Складские документы":
    st.subheader("Провести приход (IN) / списание (OUT)")
    if user is None:
        st.info("Войдите в аккаунт в боковом меню.")
    else:
        with st.form("stock_doc_form"):
            doc_type = st.selectbox("Тип", ["IN", "OUT"])
            prod_id = int(st.selectbox("Товар", products["id"], format_func=lambda x: product_names[x]))
            qty = int(st.number_input("Количество", min_value=1, step=1, value=1))
            doc_date = st.date_input("Дата", value=date.today())
            comment = st.text_input("Комментарий")
            if st.form_submit_button("Провести"):
                try:
                    res = db.process_stock_doc(branch_id, prod_id, doc_type, qty, doc_date, comment)
                    st.success(f"Документ #{res['doc_id']} проведён. Новый остаток: {res['new_amount']}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    st.subheader("Остатки на точке")
    branch_stock = stock[stock["branch_id"] == branch_id].merge(products, left_on="product_id", right_on="id")
    st.dataframe(branch_stock[["name", "category", "amount", "min_stock", "unit"]], use_container_width=True, hide_index=True)

    st.subheader("История документов")
    branch_docs = docs[docs["branch_id"] == branch_id].merge(products, left_on="product_id", right_on="id")
    st.dataframe(branch_docs[["doc_date", "doc_type", "name", "amount", "comment"]], use_container_width=True, hide_index=True)

elif page == "Отчёты":
    st.subheader("Рейтинг точек")
    st.dataframe(db.branches_rating(), use_container_width=True, hide_index=True)

elif page == "Админ-панель" and is_admin:
    tab1, tab2, tab3, tab4 = st.tabs(["Новый товар", "Цена и мин. остаток", "Пользователи", "Стоп-лист и удаление"])

    with tab1:
        with st.form("add_prod_form"):
            name = st.text_input("Название")
            category = st.text_input("Категория", value="Напитки")
            purchase_price = float(st.number_input("Закупочная цена (₸)", min_value=0.0, step=50.0, value=600.0))
            price = float(st.number_input("Цена продажи (₸)", min_value=0.0, step=50.0, value=1000.0))
            min_stock = int(st.number_input("Мин. остаток", min_value=0, step=1, value=10))
            unit = st.text_input("Ед. изм.", value="шт")
            if st.form_submit_button("Добавить"):
                try:
                    db.add_product(name, category, price, min_stock, unit, purchase_price)
                    st.success("Товар добавлен")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with tab2:
        with st.form("upd_prod_form"):
            prod_id = int(st.selectbox("Товар", products["id"], format_func=lambda x: product_names[x]))
            price = float(st.number_input("Цена (₸)", min_value=0.0, step=50.0, value=1000.0))
            min_stock = int(st.number_input("Мин. остаток", min_value=0, step=1, value=10))
            if st.form_submit_button("Сохранить"):
                try:
                    db.update_product(prod_id, price, min_stock)
                    st.success("Данные товара обновлены")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with tab3:
        users_df = db.list_users()
        st.dataframe(users_df, use_container_width=True, hide_index=True)
        if not users_df.empty:
            with st.form("role_form"):
                user_names = dict(zip(users_df["id"], users_df["username"]))
                uid = int(st.selectbox("Пользователь", users_df["id"], format_func=lambda x: user_names[x]))
                role = st.selectbox("Роль", ["user", "admin"])
                if st.form_submit_button("Назначить"):
                    try:
                        db.set_user_role(uid, role)
                        st.success("Роль обновлена")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    with tab4:
        st.subheader("Стоп-лист")
        with st.form("stop_form"):
            sp_id = int(st.selectbox("Товар", products["id"], format_func=lambda x: product_names[x], key="stop_prod"))
            in_sale = st.checkbox("В продаже (сними галочку для стоп-листа)", value=True)
            if st.form_submit_button("Обновить статус"):
                try:
                    db.set_product_stop_list(sp_id, bool(in_sale))
                    st.success("Статус стоп-листа обновлён")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

        st.divider()
        st.subheader("Удалить товар")
        with st.form("del_form"):
            dp_id = int(st.selectbox("Товар для удаления", products["id"], format_func=lambda x: product_names[x], key="del_prod"))
            if st.form_submit_button("Удалить"):
                try:
                    db.delete_product(dp_id)
                    st.success("Товар удалён")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))