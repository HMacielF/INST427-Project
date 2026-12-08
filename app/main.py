import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(page_title="Team 9 Business Report", layout="wide")

@st.cache_resource
def get_engine():
    return create_engine(st.secrets["postgres"]["url"])


@st.cache_data(ttl=600)
def run_query(sql, params=None):
    with get_engine().connect() as connection:
        return pd.read_sql(text(sql), connection, params=params)


SQL_1 = """
    -- MOST POPULAR CUSTOMER CATEGORIES
    WITH category AS (
        SELECT cc.customer_category_id AS category_id,
            cc.customer_category_name AS category_name,
            COUNT(c.customer_id) AS customers
        FROM sales.customer_categories cc
        JOIN sales.customers c USING (customer_category_id)
        GROUP BY cc.customer_category_id
    ),
    ranked AS (
        SELECT *,
            RANK() OVER (ORDER BY customers DESC) AS customer_rank
        FROM category
    )
    SELECT category_id, category_name, customers, customer_rank
    FROM ranked
    ORDER BY customer_rank;
    """

SQL_2 = """
    WITH RECURSIVE months AS (
        SELECT DATE_TRUNC('month', MIN(invoice_date)) AS month
        FROM sales.invoices
        UNION ALL
        SELECT month + INTERVAL '1 month'
        FROM months
        WHERE month < (
            SELECT DATE_TRUNC('month', MAX(invoice_date))
            FROM sales.invoices
        )
    ),
    monthly_revenue AS (
        SELECT m.month,
            COALESCE(SUM(il.extended_price), 0) AS total_revenue
        FROM months m
        LEFT JOIN sales.invoices i
            ON DATE_TRUNC('month', i.invoice_date) = m.month
        LEFT JOIN sales.invoice_lines il
            ON i.invoice_id = il.invoice_id
        GROUP BY m.month
    )
    SELECT curr.month,
        curr.total_revenue,
        prev.total_revenue AS previous_month_revenue,
        curr.total_revenue - prev.total_revenue AS revenue_difference
    FROM monthly_revenue curr
    LEFT JOIN monthly_revenue prev
        ON curr.month = prev.month + INTERVAL '1 month'
    ORDER BY curr.month;
"""

SQL_3 = """
    -- SALES REP PERFORMANCE
    WITH rep_sales AS (
        -- Totals per sales rep
        SELECT p.person_id,
            p.full_name AS sales_rep,
            COUNT(DISTINCT i.invoice_id) AS invoices,
            SUM(il.quantity) AS units_sold,
            SUM(il.extended_price - il.tax_amount) AS revenue,
            SUM(il.line_profit) AS profit
        FROM sales.invoices i
        JOIN sales.invoice_lines il USING (invoice_id)
        JOIN application.people p ON p.person_id = i.salesperson_person_id
        WHERE NOT i.is_credit_note
            AND i.invoice_date BETWEEN :start_date AND :end_date
        GROUP BY p.person_id, p.full_name
    ),
    -- Add rank, share of revenue, margin, and average invoice
    ranked AS (
        SELECT *,
            RANK() OVER (ORDER BY revenue DESC) AS revenue_rank,
            ROUND(100.0 * revenue / SUM(revenue) OVER (), 1) AS pct_of_company_revenue,
            ROUND(100.0 * profit / revenue, 1) AS profit_margin_pct,
            ROUND(revenue / invoices, 2) AS avg_revenue_per_invoice
        FROM rep_sales
    )
    SELECT sales_rep, invoices, units_sold, revenue, profit,
        profit_margin_pct, pct_of_company_revenue, avg_revenue_per_invoice, revenue_rank
    FROM ranked
    ORDER BY revenue_rank;
    """

SQL_4 = """
    -- CUSTOMERS WITH THE MOST TRANSACTIONS (CTE with Window Function)
    WITH customer_transactions_ranked AS (
        SELECT
            c.customer_id,
            c.customer_name,
            COUNT(*) AS transactions,
            RANK() OVER (ORDER BY COUNT(*) DESC) AS transaction_rank
        FROM sales.customers c
        JOIN sales.customer_transactions ct USING (customer_id)
        GROUP BY c.customer_id, c.customer_name
    )
    SELECT
        customer_id,
        customer_name,
        transactions,
        transaction_rank
    FROM customer_transactions_ranked
    WHERE STRPOS(LOWER(customer_name), LOWER(:search)) > 0
    ORDER BY transaction_rank, customer_name
    LIMIT :top_n;
    """

st.title("INST427 Team 9: Business Report")
