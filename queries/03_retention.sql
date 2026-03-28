-- ============================================================
-- 03. Retention Rate Analysis
-- Calculate month-over-month retention rates
-- ============================================================

-- Monthly retention: of customers active in month N,
-- what percentage were also active in month N+1?

WITH monthly_active AS (
    SELECT DISTINCT
        customer_id,
        TO_CHAR(invoice_date, 'YYYY-MM') AS active_month,
        DATE_TRUNC('month', invoice_date) AS month_date
    FROM transactions
),
retention_pairs AS (
    SELECT
        m1.active_month AS current_month,
        COUNT(DISTINCT m1.customer_id) AS active_customers,
        COUNT(DISTINCT m2.customer_id) AS retained_next_month
    FROM monthly_active m1
    LEFT JOIN monthly_active m2
        ON m1.customer_id = m2.customer_id
        AND m2.month_date = m1.month_date + INTERVAL '1 month'
    GROUP BY m1.active_month
)
SELECT
    current_month,
    active_customers,
    retained_next_month,
    ROUND((retained_next_month * 100.0 / active_customers)::NUMERIC, 1) AS retention_rate_pct
FROM retention_pairs
ORDER BY current_month;

-- Retention by customer segment (one-time vs repeat)
SELECT
    CASE
        WHEN total_orders = 1 THEN '1. One-time'
        WHEN total_orders BETWEEN 2 AND 3 THEN '2. 2-3 orders'
        WHEN total_orders BETWEEN 4 AND 10 THEN '3. 4-10 orders'
        ELSE '4. 10+ orders'
    END AS customer_segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(total_revenue)::NUMERIC, 2) AS avg_lifetime_revenue,
    ROUND(SUM(total_revenue)::NUMERIC, 2) AS segment_total_revenue,
    ROUND((COUNT(*) * 100.0 / (SELECT COUNT(*) FROM customers))::NUMERIC, 1) AS pct_of_customers,
    ROUND((SUM(total_revenue) * 100.0 / (SELECT SUM(total_revenue) FROM customers))::NUMERIC, 1) AS pct_of_revenue
FROM customers
GROUP BY customer_segment
ORDER BY customer_segment;
