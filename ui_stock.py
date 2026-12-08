from datetime import date
import streamlit as st
import db


def render_stock(branch_id: int, user, products, product_names: dict, stock, docs) -> None:
    st.subheader("Провести приход (IN) / списание (OUT)")
    if user is None:
        st.info("Войдите в аккаунт в боковом меню.")
    else:
        with st.form("stock_doc_form"):
            doc_type = st.selectbox("Тип", ["IN", "OUT"])
            prod_id = int(
                st.selectbox("Товар", products["id"], format_func=lambda x: product_names[x])
            )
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
    branch_stock = stock[stock["branch_id"] == branch_id].merge(
        products, left_on="product_id", right_on="id"
    )
    st.dataframe(
        branch_stock[["name", "category", "amount", "min_stock", "unit"]],
        use_container_width=True,
        hide_index=True,
    )

    st.subheader("История документов")
    branch_docs = docs[docs["branch_id"] == branch_id].merge(
        products, left_on="product_id", right_on="id"
    )
    st.dataframe(
        branch_docs[["doc_date", "doc_type", "name", "amount", "comment"]],
        use_container_width=True,
        hide_index=True,
    )