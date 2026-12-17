import streamlit as st
from src.ui.user import auth as auth_db
from src.ui.user import inventory as inv_db


def render_admin(products, product_names, current_user_id=None):
    t1, t2, t3, t4 = st.tabs(
        ["Новый товар", "Цена и мин. остаток", "Пользователи", "Стоп-лист и удаление"]
    )

    with t1:
        with st.form("add_prod_form"):
            name = st.text_input("Название")
            category = st.text_input("Категория", value="Напитки")
            purchase = float(
                st.number_input("Закупочная цена (₸)", min_value=0.0, step=50.0, value=600.0)
            )
            price = float(
                st.number_input("Цена продажи (₸)", min_value=0.0, step=50.0, value=1000.0)
            )
            min_stock = int(st.number_input("Мин. остаток", min_value=0, step=1, value=10))
            unit = st.text_input("Ед. изм.", value="шт")
            if st.form_submit_button("Добавить"):
                try:
                    inv_db.add_product(name, category, price, min_stock, unit, purchase)
                    st.success("Товар добавлен")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with t2:
        with st.form("upd_prod_form"):
            prod_id = int(
                st.selectbox("Товар", products["id"], format_func=lambda x: product_names[x])
            )
            price = float(st.number_input("Цена (₸)", min_value=0.0, step=50.0, value=1000.0))
            min_stock = int(st.number_input("Мин. остаток", min_value=0, step=1, value=10))
            if st.form_submit_button("Сохранить"):
                try:
                    inv_db.update_product(prod_id, price, min_stock)
                    st.success("Данные товара обновлены")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    with t3:
        users_df = auth_db.list_users()
        st.dataframe(users_df, use_container_width=True, hide_index=True)
        if not users_df.empty:
            with st.form("role_form"):
                user_labels = {
                    int(row["id"]): f'{row["username"]} (сейчас: {row["role"]})'
                    for _, row in users_df.iterrows()
                }
                uid = int(
                    st.selectbox(
                        "Пользователь",
                        list(user_labels.keys()),
                        format_func=lambda x: user_labels[x],
                    )
                )
                role = st.selectbox("Роль", ["user", "admin", "ban"])
                if st.form_submit_button("Назначить"):
                    try:
                        auth_db.set_user_role(uid, role, actor_id=current_user_id)
                        st.success("Роль обновлена")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))

    with t4:
        st.subheader("Стоп-лист")
        with st.form("stop_form"):
            sp_id = int(
                st.selectbox(
                    "Товар",
                    products["id"],
                    format_func=lambda x: product_names[x],
                    key="stop_prod",
                )
            )
            in_sale = st.checkbox("В продаже (сними галочку для стоп-листа)", value=True)
            if st.form_submit_button("Обновить статус"):
                try:
                    inv_db.set_product_stop_list(sp_id, bool(in_sale))
                    st.success("Статус стоп-листа обновлён")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

        st.divider()
        st.subheader("Удалить товар")
        with st.form("del_form"):
            dp_id = int(
                st.selectbox(
                    "Товар для удаления",
                    products["id"],
                    format_func=lambda x: product_names[x],
                    key="del_prod",
                )
            )
            if st.form_submit_button("Удалить"):
                try:
                    inv_db.delete_product(dp_id)
                    st.success("Товар удалён")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))