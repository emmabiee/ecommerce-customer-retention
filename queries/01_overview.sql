-- ============================================================
-- 01. Business Overview
-- High-level metrics for the online retail store
-- ============================================================

-- Key business metrics
SELECT
    COUNT(DISTINCT customer_id) AS total_customers,
    COUNT(DISTINCT invoice) AS total_orders,
    SUM(quantity) AS total_items_sold,
    ROUND(SUM(revenue)::NUMERIC, 2) AS total_revenue,
    ROUND(AVG(revenue)::NUMERIC, 2) AS avg_revenue_per_line,
    ROUND((SUM(revenue) / COUNT(DISTINCT invoice))::NUMERIC, 2) AS avg_order_value,
    ROUND((SUM(revenue) / COUNT(DISTINCT customer_id))::NUMERIC, 2) AS avg_revenue_per_customer,
    MIN(invoice_date) AS first_transaction,
    MAX(invoice_date) AS last_transaction
FROM transactions;

-- Monthly revenue trend
SELECT
    TO_CHAR(invoice_date, 'YYYY-MM') AS month,
    COUNT(DISTINCT customer_id) AS active_customers,
    COUNT(DISTINCT invoice) AS orders,
    ROUND(SUM(revenue)::NUMERIC, 2) AS revenue,
    ROUND((SUM(revenue) / COUNT(DISTINCT invoice))::NUMERIC, 2) AS avg_order_value
FROM transactions
GROUP BY TO_CHAR(invoice_date, 'YYYY-MM')
ORDER BY month;

-- Revenue by country (top 10)
SELECT
    country,
    COUNT(DISTINCT customer_id) AS customers,
    COUNT(DISTINCT invoice) AS orders,
    ROUND(SUM(revenue)::NUMERIC, 2) AS revenue,
    ROUND((SUM(revenue) * 100.0 / (SELECT SUM(revenue) FROM transactions))::NUMERIC, 1) AS pct_of_total
FROM transactions
GROUP BY country
ORDER BY revenue DESC
LIMIT 10;
