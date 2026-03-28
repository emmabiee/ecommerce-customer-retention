-- ============================================================
-- 04. Churn Analysis
-- Identify churned customers and analyse churn patterns
-- ============================================================

-- Define churn: customer hasn't purchased in 90+ days
-- from the last date in the dataset

WITH last_dataset_date AS (
    SELECT MAX(invoice_date) AS max_date FROM transactions
),
customer_status AS (
    SELECT
        c.customer_id,
        c.country,
        c.first_purchase,
        c.last_purchase,
        c.total_orders,
        c.total_revenue,
        d.max_date,
        d.max_date::DATE - c.last_purchase::DATE AS days_since_last_purchase,
        CASE
            WHEN d.max_date::DATE - c.last_purchase::DATE <= 30 THEN 'Active'
            WHEN d.max_date::DATE - c.last_purchase::DATE <= 90 THEN 'At Risk'
            ELSE 'Churned'
        END AS customer_status
    FROM customers c
    CROSS JOIN last_dataset_date d
)
SELECT
    customer_status,
    COUNT(*) AS customer_count,
    ROUND((COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ())::NUMERIC, 1) AS pct_of_total,
    ROUND(AVG(total_revenue)::NUMERIC, 2) AS avg_revenue,
    ROUND(AVG(total_orders)::NUMERIC, 1) AS avg_orders,
    ROUND(AVG(days_since_last_purchase)::NUMERIC, 0) AS avg_days_inactive
FROM customer_status
GROUP BY customer_status
ORDER BY customer_status;

-- Churn by cohort month
WITH last_dataset_date AS (
    SELECT MAX(invoice_date) AS max_date FROM transactions
),
customer_cohort AS (
    SELECT
        customer_id,
        TO_CHAR(first_purchase::DATE, 'YYYY-MM') AS cohort_month,
        CASE
            WHEN (SELECT max_date FROM last_dataset_date)::DATE - last_purchase::DATE > 90 THEN 'Churned'
            ELSE 'Retained'
        END AS status
    FROM customers
)
SELECT
    cohort_month,
    COUNT(*) AS cohort_size,
    SUM(CASE WHEN status = 'Churned' THEN 1 ELSE 0 END) AS churned,
    SUM(CASE WHEN status = 'Retained' THEN 1 ELSE 0 END) AS retained,
    ROUND((SUM(CASE WHEN status = 'Churned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*))::NUMERIC, 1) AS churn_rate_pct
FROM customer_cohort
GROUP BY cohort_month
ORDER BY cohort_month;

-- Revenue at risk from at-risk customers
WITH last_dataset_date AS (
    SELECT MAX(invoice_date) AS max_date FROM transactions
)
SELECT
    CASE
        WHEN d.max_date::DATE - c.last_purchase::DATE <= 30 THEN 'Active'
        WHEN d.max_date::DATE - c.last_purchase::DATE <= 90 THEN 'At Risk'
        ELSE 'Churned'
    END AS customer_status,
    ROUND(SUM(c.total_revenue)::NUMERIC, 2) AS total_historical_revenue,
    ROUND(AVG(c.total_revenue / c.total_orders)::NUMERIC, 2) AS avg_order_value,
    ROUND(SUM(c.total_revenue) * 100.0 / (SELECT SUM(total_revenue) FROM customers), 1) AS pct_of_total_revenue
FROM customers c
CROSS JOIN last_dataset_date d
GROUP BY customer_status
ORDER BY customer_status;
