from datetime import date
import streamlit as st
from src.ui.user import inventory as inv_db

def render_stock(branch_id, user, products, product_names, stock, docs):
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
                    res = inv_db.process_stock_doc(branch_id, prod_id, doc_type, qty, doc_date, comment)
                    st.success(f"Документ #{res['doc_id']} проведён. Новый остаток: {res['new_amount']}")
                    st.rerun()
                except Exception as e:
                    st.error(str(e))

    st.subheader("Остатки на точке")
    b_stock = stock[stock["branch_id"] == branch_id].merge(products, left_on="product_id", right_on="id")
    st.dataframe(b_stock[["name", "category", "amount", "min_stock", "unit"]], use_container_width=True, hide_index=True)

    st.subheader("История документов")
    b_docs = docs[docs["branch_id"] == branch_id].merge(products, left_on="product_id", right_on="id")
    st.dataframe(b_docs[["doc_date", "doc_type", "name", "amount", "comment"]], use_container_width=True, hide_index=True)