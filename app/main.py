import streamlit as st
from database import SQL_1, SQL_2, SQL_3, SQL_4, run_query

st.set_page_config(page_title="WWI Sales Report — Team 9", layout="wide")
st.title("WWI Sales & Customer Analytics")
st.caption("Wide World Importers (WWI) PostgreSQL Dashboard | Team 9")

# Two simple queries for default date bounds on Sales Rep Performance
min_date = run_query(
    "SELECT MIN(invoice_date)::date AS first_date FROM sales.invoices;"
).iloc[0]["first_date"]

max_date = run_query(
    "SELECT MAX(invoice_date)::date AS last_date FROM sales.invoices;"
).iloc[0]["last_date"]

with st.sidebar:
    st.header("Filters")
    start_date = st.date_input(
        "Start date",
        value=min_date,
        min_value=min_date,
        max_value=max_date,
    )
    end_date = st.date_input(
        "End date",
        value=max_date,
        min_value=min_date,
        max_value=max_date,
    )
    st.caption("Start and end dates filter Sales Rep Performance.")

if start_date > end_date:
    st.error("Start date must be on or before end date.")
    st.stop()

st.divider()

# 1. Customer Categories (Ranked by customer count)
st.header("1. Customer Categories")
st.write("Customer counts and rankings across WWI customer categories.")
df_1 = run_query(SQL_1)
if df_1.empty:
    st.info("No customer category data found.")
else:
    top_cat = df_1.iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Categories", len(df_1))
    c2.metric("Top Category", top_cat["category_name"])
    c3.metric("Top Category Customers", int(top_cat["customers"]))
    st.bar_chart(df_1, x="category_name", y="customers", color="#2563EB")
    with st.expander("View category table"):
        st.dataframe(df_1, hide_index=True)

st.divider()

# 2. Monthly Revenue & Month-over-Month Change
st.header("2. Monthly Revenue & Month-over-Month Change")
st.write("WWI monthly invoice revenue compared against the prior month.")
df_2 = run_query(SQL_2)
if df_2.empty:
    st.info("No monthly revenue data found.")
else:
    latest = df_2.iloc[-1]
    diff_val = latest["revenue_difference"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Months", len(df_2))
    c2.metric("Latest Month Revenue", f"${latest['total_revenue']:,.0f}")
    c3.metric(
        "Latest MoM Change",
        "N/A" if diff_val is None else f"${diff_val:,.0f}",
    )
    st.line_chart(
        df_2,
        x="month",
        y=["total_revenue", "previous_month_revenue"],
        color=["#0D9488", "#F59E0B"],
    )
    with st.expander("View monthly table"):
        st.dataframe(df_2, hide_index=True)

st.divider()

# 3. Sales Rep Performance
st.header("3. Sales Rep Performance")
st.write("Non-credit invoice revenue, profit, margin, and company share for the selected dates.")
df_3 = run_query(SQL_3, {"start_date": start_date, "end_date": end_date})
if df_3.empty:
    st.info("No sales rep data found for this date range.")
else:
    top_rep = df_3.iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Sales Reps", len(df_3))
    c2.metric("Top Rep", top_rep["sales_rep"])
    c3.metric("Top Rep Revenue", f"${top_rep['revenue']:,.0f}")
    st.bar_chart(
        df_3,
        x="sales_rep",
        y=["revenue", "profit"],
        color=["#4F46E5", "#10B981"],
    )
    st.dataframe(df_3, hide_index=True)

st.divider()

# 4. Top Customers by Transaction Count
st.header("4. Customers with the Most Transactions")
st.write("Customer transaction counts and overall ranks with search and top-N controls.")
col_search, col_top = st.columns([2, 1])
with col_search:
    search = st.text_input("Search customer name", value="", max_chars=100)
with col_top:
    top_n = st.slider("Top N customers", min_value=1, max_value=50, value=10)

df_4 = run_query(SQL_4, {"search": search, "top_n": top_n})
if df_4.empty:
    st.info("No matching customer transactions found.")
else:
    top_cust = df_4.iloc[0]
    c1, c2, c3 = st.columns(3)
    c1.metric("Shown Customers", len(df_4))
    c2.metric("Top Transactions", int(top_cust["transactions"]))
    c3.metric("Best Rank", int(top_cust["transaction_rank"]))
    st.bar_chart(df_4, x="customer_name", y="transactions", color="#E11D48")
    with st.expander("View customer table"):
        st.dataframe(df_4, hide_index=True)