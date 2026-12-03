from datetime import date
import plotly.express as px
import streamlit as st
import db

st.set_page_config(page_title="Quick Resto", layout="wide")
st.session_state.setdefault("user", None)
st.session_state.setdefault("page", "Главная")

st.sidebar.title("Quick Resto")
user = st.session_state.user

if not user:
    mode = st.sidebar.radio("Аккаунт", ["Вход", "Регистрация"], horizontal=True)
    with st.sidebar.form("auth"):
        u = st.text_input("Логин")
        p = st.text_input("Пароль", type="password")
        ok = st.form_submit_button("Войти" if mode == "Вход" else "Создать", use_container_width=True)
    if ok:
        try:
            st.session_state.user = db.login_user(u, p) if mode == "Вход" else db.register_user(u, p)
            if not st.session_state.user:
                st.sidebar.error("Неверный логин или пароль")
            else:
                st.rerun()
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

b_map = dict(zip(branches["id"], branches["name"]))
p_map = dict(zip(products["id"], products["name"]))
branch_id = st.sidebar.selectbox("Кофейня", branches["id"], format_func=lambda x: b_map[x])

is_admin = bool(user and user["role"] == "admin")
pages = ["Главная", "Продажи", "Номенклатура", "Складские документы", "Отчёты"] + (["Админ-панель"] if is_admin else [])
if st.session_state.page not in pages:
    st.session_state.page = "Главная"

for p in pages:
    if st.sidebar.button(p, use_container_width=True, type="primary" if st.session_state.page == p else "secondary"):
        st.session_state.page = p
        st.rerun()

page = st.session_state.page
st.title(f"Quick Resto — {page}")
st.caption(f"Кофейня: {b_map[branch_id]}")

if page == "Главная":
    st.caption(f"Дата данных: {db.last_date(branch_id)}")
    stats = db.today_stats(branch_id)

    def get_m(st_name: str, col: str) -> int:
        r = stats[stats["status"] == st_name]
        return int(r[col].iloc[0]) if not r.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Выручка за день", f"{get_m('Paid', 'total_sum')} ₸")
    c2.metric("Оплачено чеков", get_m("Paid", "checks_count"))
    c3.metric("Возвраты", get_m("Refund", "checks_count"))
    c4.metric("Отмены", get_m("Cancelled", "checks_count"))

    pay = db.today_payments(branch_id)
    if not pay.empty:
        st.dataframe(pay, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Топ 5 блюд")
        days = {"Сегодня": 1, "7 дней": 7, "30 дней": 30}[st.selectbox("Период", ["Сегодня", "7 дней", "30 дней"], index=1)]
        top_df = db.top_products(branch_id, days)
        if not top_df.empty:
            st.plotly_chart(px.pie(top_df, names="name", values="revenue", hole=0.5), use_container_width=True)
            st.dataframe(top_df, use_container_width=True, hide_index=True)
    with col2:
        st.subheader("Средний чек")
        st.metric("Средний чек", f"{db.avg_check(branch_id)} ₸")
        st.subheader("Выручка по дням")
        d_df = db.daily_revenue(branch_id)
        if not d_df.empty:
            st.plotly_chart(px.bar(d_df, x="created_at", y="revenue"), use_container_width=True)

elif page == "Продажи":
    c1, c2, c3, c4 = st.columns(4)
    st_f = c1.selectbox("Статус", ["All", "Paid", "Refund", "Cancelled"])
    pay_f = c2.selectbox("Оплата", ["All", "Card", "Cash", "Kaspi QR"])
    d1 = c3.date_input("С даты", value=None)
    d2 = c4.date_input("По дату", value=None)
    st.dataframe(db.sales_log(branch_id, st_f, pay_f, d1, d2), use_container_width=True, hide_index=True)

elif page == "Номенклатура":
    st.dataframe(products, use_container_width=True, hide_index=True)

elif page == "Складские документы":
    st.subheader("Провести приход (IN) / списание (OUT)")
    if not user:
        st.info("Войдите в аккаунт в боковом меню.")
    else:
        with st.form("doc"):
            t = st.selectbox("Тип", ["IN", "OUT"])
            pid = st.selectbox("Товар", products["id"], format_func=lambda x: p_map[x])
            qty = st.number_input("Количество", min_value=1, step=1, value=1)
            dt = st.date_input("Дата", value=date.today())
            cmt = st.text_input("Комментарий")
            if st.form_submit_button("Провести"):
                try:
                    res = db.process_stock_doc(branch_id, int(pid), t, int(qty), dt, cmt)
                    st.success(f"Документ #{res['doc_id']} проведён. Остаток: {res['new_amount']}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    st.subheader("Остатки на точке")
    st.dataframe(
        stock[stock["branch_id"] == branch_id].merge(products, left_on="product_id", right_on="id")[
            ["name", "category", "amount", "min_stock", "unit"]
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.subheader("История документов")
    st.dataframe(
        docs[docs["branch_id"] == branch_id].merge(products, left_on="product_id", right_on="id")[
            ["doc_date", "doc_type", "name", "amount", "comment"]
        ],
        use_container_width=True,
        hide_index=True,
    )

elif page == "Отчёты":
    st.subheader("Рейтинг точек")
    st.dataframe(db.branches_rating(), use_container_width=True, hide_index=True)

elif page == "Админ-панель" and is_admin:
    t1, t2, t3, t4 = st.tabs(["Новый товар", "Цена и мин. остаток", "Пользователи", "Стоп-лист и удаление"])
    with t1:
        with st.form("add_p"):
            name = st.text_input("Название")
            cat = st.text_input("Категория", value="Напитки")
            purchase_price = st.number_input("Закупочная цена (₸)", min_value=0.0, step=50.0, value=600.0)
            price = st.number_input("Цена продажи (₸)", min_value=0.0, step=50.0, value=1000.0)
            ms = st.number_input("Мин. остаток", min_value=0, step=1, value=10)
            unit = st.text_input("Ед. изм.", value="шт")
            if st.form_submit_button("Добавить"):
                try:
                    db.add_product(name, cat, float(price), int(ms), unit, float(purchase_price))
                    st.success("Добавлено")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))
    with t2:
        with st.form("upd_p"):
            pid = st.selectbox("Товар", products["id"], format_func=lambda x: p_map[x])
            price = st.number_input("Цена (₸)", min_value=0.0, step=50.0, value=1000.0)
            ms = st.number_input("Мин. остаток", min_value=0, step=1, value=10)
            if st.form_submit_button("Сохранить"):
                db.update_product(int(pid), float(price), int(ms))
                st.success("Обновлено")
                st.rerun()
    with t3:
        udf = db.list_users()
        st.dataframe(udf, use_container_width=True, hide_index=True)
        if not udf.empty:
            with st.form("role"):
                u_map = dict(zip(udf["id"], udf["username"]))
                uid = st.selectbox("Пользователь", udf["id"], format_func=lambda x: u_map[x])
                role = st.selectbox("Роль", ["user", "admin"])
                if st.form_submit_button("Назначить"):
                    db.set_user_role(int(uid), role)
                    st.success("Роль обновлена")
                    st.rerun()
    with t4:
        st.subheader("Стоп-лист")
        with st.form("stop_list_form"):
            sp_id = st.selectbox("Товар", products["id"], format_func=lambda x: p_map[x], key="stop_prod")
            in_sale = st.checkbox("В продаже (сними галочку для стоп-листа)", value=True)
            if st.form_submit_button("Обновить статус"):
                try:
                    db.set_product_stop_list(int(sp_id), bool(in_sale))
                    st.success("Статус стоп-листа обновлён")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

        st.divider()
        st.subheader("Удалить товар")
        with st.form("del_prod_form"):
            dp_id = st.selectbox("Товар для удаления", products["id"], format_func=lambda x: p_map[x], key="del_prod")
            if st.form_submit_button("Удалить"):
                try:
                    db.delete_product(int(dp_id))
                    st.success("Товар удалён")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

elif page == "Тех поддержкка":
    st.subheader("Связь с нами:")