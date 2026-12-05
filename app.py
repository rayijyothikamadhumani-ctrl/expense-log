import streamlit as st

st.title("Quick Expense Log")

if "expenses" not in st.session_state:
    st.session_state.expenses = []

with st.form("add_expense", clear_on_submit=True):
    item = st.text_input("What did you buy?")
    category = st.selectbox("Category", ["Food", "Travel", "Shopping", "Bills", "Other"])
    amount = st.number_input("How much did it cost?", min_value=0.0, step=1.0)
    submitted = st.form_submit_button("Add Expense")

    if submitted and item:
        st.session_state.expenses.append({
            "Item": item,
            "Category": category,
            "Amount": amount,
        })

if st.session_state.expenses:
    st.subheader("Your Expenses")
    st.table(st.session_state.expenses)

    total = sum(e["Amount"] for e in st.session_state.expenses)
    st.metric("Total Spent", f"{total:.2f}")

    # Add up spending for each category
    category_totals = {}
    for e in st.session_state.expenses:
        cat = e["Category"]
        category_totals[cat] = category_totals.get(cat, 0) + e["Amount"]

    st.subheader("Spending by Category")
    st.bar_chart(category_totals)
