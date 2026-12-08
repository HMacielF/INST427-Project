-- Audit table for customer changes
CREATE TABLE IF NOT EXISTS sales.customers_audit (
    audit_id                      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id                   INTEGER NOT NULL,
    operation_type                TEXT NOT NULL CHECK (operation_type IN ('INSERT', 'UPDATE', 'DELETE')),
    changed_at                    TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    changed_by                    TEXT NOT NULL DEFAULT current_user,
    old_customer_name             VARCHAR(200),
    new_customer_name             VARCHAR(200),
    old_phone_number              VARCHAR(40),
    new_phone_number              VARCHAR(40),
    old_payment_days              INTEGER,
    new_payment_days              INTEGER,
    old_delivery_address_line_1   VARCHAR(120),
    new_delivery_address_line_1   VARCHAR(120),
    old_delivery_address_line_2   VARCHAR(120),
    new_delivery_address_line_2   VARCHAR(120)
);

-- Trigger function to log changes
CREATE OR REPLACE FUNCTION sales.fn_customer_info()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO sales.customers_audit (
        customer_id,
        operation_type,
        old_customer_name,
        new_customer_name,
        old_phone_number,
        new_phone_number,
        old_payment_days,
        new_payment_days,
        old_delivery_address_line_1,
        new_delivery_address_line_1,
        old_delivery_address_line_2,
        new_delivery_address_line_2
    )
    VALUES (
        COALESCE(NEW.customer_id, OLD.customer_id),
        TG_OP,
        OLD.customer_name,
        NEW.customer_name,
        OLD.phone_number,
        NEW.phone_number,
        OLD.payment_days,
        NEW.payment_days,
        OLD.delivery_address_line_1,
        NEW.delivery_address_line_1,
        OLD.delivery_address_line_2,
        NEW.delivery_address_line_2
    );
    RETURN COALESCE(NEW, OLD);
END;
$$;

-- Attach trigger to sales.customers
DROP TRIGGER IF EXISTS trg_customer_info ON sales.customers;

CREATE TRIGGER trg_customer_info
AFTER INSERT OR UPDATE OR DELETE
ON sales.customers
FOR EACH ROW
EXECUTE FUNCTION sales.fn_customer_info();

-- Test trigger without keeping test changes
BEGIN;

UPDATE sales.customers
SET customer_name = 'Hello World',
    phone_number = '(301) 123-4567',
    payment_days = 999,
    delivery_address_line_1 = 'CCC',
    delivery_address_line_2 = '202 Farm Drive'
WHERE customer_id = 1;

SELECT *
FROM sales.customers_audit
WHERE customer_id = 1
ORDER BY audit_id DESC;

ROLLBACK;

-- Check performance with EXPLAIN ANALYZE
EXPLAIN (ANALYZE)
WITH rep_sales AS (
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
    GROUP BY p.person_id
),
ranked AS (
    SELECT *,
           RANK() OVER (ORDER BY revenue DESC) AS revenue_rank,
           ROUND(100.0 * revenue / SUM(revenue) OVER (), 1) AS pct_of_company_revenue,
           ROUND(100.0 * profit / revenue, 1) AS profit_margin_pct,
           ROUND(revenue / invoices, 2) AS avg_revenue_per_invoice
    FROM rep_sales
)
SELECT sales_rep,
       invoices,
       units_sold,
       revenue,
       profit,
       profit_margin_pct,
       pct_of_company_revenue,
       avg_revenue_per_invoice,
       revenue_rank
FROM ranked
ORDER BY revenue_rank;

-- Add indexes and update stats
CREATE INDEX IF NOT EXISTS idx_people_person_id
ON application.people (person_id);

CREATE INDEX IF NOT EXISTS idx_invoices_invoice_id
ON sales.invoices (invoice_id);

CREATE INDEX IF NOT EXISTS idx_invoices_salesperson_person_id
ON sales.invoices (salesperson_person_id);

CREATE INDEX IF NOT EXISTS idx_invoices_is_credit_note
ON sales.invoices (is_credit_note);

ANALYZE application.people;
ANALYZE sales.invoices;

-- Query 1: Most popular customer categories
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
SELECT category_id,
       category_name,
       customers,
       customer_rank
FROM ranked
ORDER BY customer_rank;

-- Query 2: Monthly revenue and month-over-month change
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

-- Query 3: Sales rep performance (replace :start_date and :end_date if running in SQL)
WITH rep_sales AS (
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
ranked AS (
    SELECT *,
           RANK() OVER (ORDER BY revenue DESC) AS revenue_rank,
           ROUND(100.0 * revenue / SUM(revenue) OVER (), 1) AS pct_of_company_revenue,
           ROUND(100.0 * profit / revenue, 1) AS profit_margin_pct,
           ROUND(revenue / invoices, 2) AS avg_revenue_per_invoice
    FROM rep_sales
)
SELECT sales_rep,
       invoices,
       units_sold,
       revenue,
       profit,
       profit_margin_pct,
       pct_of_company_revenue,
       avg_revenue_per_invoice,
       revenue_rank
FROM ranked
ORDER BY revenue_rank;

-- Query 4: Top customers by transactions (replace :search and :top_n if running in SQL)
WITH customer_transactions_ranked AS (
    SELECT c.customer_id,
           c.customer_name,
           COUNT(*) AS transactions,
           RANK() OVER (ORDER BY COUNT(*) DESC) AS transaction_rank
    FROM sales.customers c
    JOIN sales.customer_transactions ct USING (customer_id)
    GROUP BY c.customer_id, c.customer_name
)
SELECT customer_id,
       customer_name,
       transactions,
       transaction_rank
FROM customer_transactions_ranked
WHERE STRPOS(LOWER(customer_name), LOWER(:search)) > 0
ORDER BY transaction_rank, customer_name
LIMIT :top_n;