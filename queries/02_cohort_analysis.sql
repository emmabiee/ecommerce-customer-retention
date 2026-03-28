-- ============================================================
-- 02. Cohort Analysis
-- Group customers by their first purchase month and track
-- how many return in subsequent months
-- ============================================================

-- Step 1: Identify each customer's cohort (first purchase month)
-- Step 2: For each transaction, calculate months since first purchase
-- Step 3: Count distinct customers per cohort per period

WITH customer_cohort AS (
    SELECT
        customer_id,
        TO_CHAR(MIN(invoice_date), 'YYYY-MM') AS cohort_month,
        DATE_TRUNC('month', MIN(invoice_date)) AS cohort_date
    FROM transactions
    GROUP BY customer_id
),
customer_activity AS (
    SELECT
        t.customer_id,
        cc.cohort_month,
        TO_CHAR(t.invoice_date, 'YYYY-MM') AS activity_month,
        EXTRACT(YEAR FROM AGE(DATE_TRUNC('month', t.invoice_date), cc.cohort_date)) * 12
        + EXTRACT(MONTH FROM AGE(DATE_TRUNC('month', t.invoice_date), cc.cohort_date)) AS month_offset
    FROM transactions t
    JOIN customer_cohort cc ON t.customer_id = cc.customer_id
)
SELECT
    cohort_month,
    month_offset,
    COUNT(DISTINCT customer_id) AS customers,
    FIRST_VALUE(COUNT(DISTINCT customer_id)) OVER (
        PARTITION BY cohort_month ORDER BY month_offset
    ) AS cohort_size,
    ROUND(
        COUNT(DISTINCT customer_id) * 100.0 /
        FIRST_VALUE(COUNT(DISTINCT customer_id)) OVER (
            PARTITION BY cohort_month ORDER BY month_offset
        ), 1
    ) AS retention_pct
FROM customer_activity
WHERE month_offset >= 0 AND month_offset <= 12
GROUP BY cohort_month, month_offset
ORDER BY cohort_month, month_offset;
