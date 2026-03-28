-- ============================================================
-- 05. Customer Lifetime Value (CLV) Analysis
-- Estimate customer value using historical purchasing behaviour
-- ============================================================

-- CLV components: avg order value × purchase frequency × customer lifespan

WITH clv_inputs AS (
    SELECT
        customer_id,
        COUNT(DISTINCT invoice) AS total_orders,
        ROUND(SUM(revenue)::NUMERIC, 2) AS total_revenue,
        ROUND((SUM(revenue) / COUNT(DISTINCT invoice))::NUMERIC, 2) AS avg_order_value,
        -- Customer lifespan in months (min 1)
        GREATEST(
            1,
            EXTRACT(YEAR FROM AGE(MAX(invoice_date), MIN(invoice_date))) * 12
            + EXTRACT(MONTH FROM AGE(MAX(invoice_date), MIN(invoice_date)))
        ) AS lifespan_months,
        -- Purchase frequency per month
        ROUND(
            (COUNT(DISTINCT invoice)::NUMERIC /
            GREATEST(1,
                EXTRACT(YEAR FROM AGE(MAX(invoice_date), MIN(invoice_date))) * 12
                + EXTRACT(MONTH FROM AGE(MAX(invoice_date), MIN(invoice_date)))
            ))::NUMERIC, 2
        ) AS orders_per_month
    FROM transactions
    GROUP BY customer_id
)
SELECT
    customer_id,
    total_orders,
    total_revenue,
    avg_order_value,
    lifespan_months,
    orders_per_month,
    -- Projected 12-month CLV
    ROUND((avg_order_value * orders_per_month * 12)::NUMERIC, 2) AS projected_annual_clv
FROM clv_inputs
ORDER BY projected_annual_clv DESC
LIMIT 50;

-- CLV distribution by decile
WITH clv_calc AS (
    SELECT
        customer_id,
        SUM(revenue) AS total_revenue,
        NTILE(10) OVER (ORDER BY SUM(revenue)) AS revenue_decile
    FROM transactions
    GROUP BY customer_id
)
SELECT
    revenue_decile,
    COUNT(*) AS customers,
    ROUND(MIN(total_revenue)::NUMERIC, 2) AS min_revenue,
    ROUND(MAX(total_revenue)::NUMERIC, 2) AS max_revenue,
    ROUND(AVG(total_revenue)::NUMERIC, 2) AS avg_revenue,
    ROUND(SUM(total_revenue)::NUMERIC, 2) AS total_revenue,
    ROUND((SUM(total_revenue) * 100.0 / (SELECT SUM(revenue) FROM transactions))::NUMERIC, 1) AS pct_of_total
FROM clv_calc
GROUP BY revenue_decile
ORDER BY revenue_decile;

-- Top 10% of customers drive what % of revenue?
WITH ranked AS (
    SELECT
        customer_id,
        SUM(revenue) AS total_revenue,
        NTILE(10) OVER (ORDER BY SUM(revenue) DESC) AS decile
    FROM transactions
    GROUP BY customer_id
)
SELECT
    CASE WHEN decile = 1 THEN 'Top 10%' ELSE 'Bottom 90%' END AS segment,
    COUNT(*) AS customers,
    ROUND(SUM(total_revenue)::NUMERIC, 2) AS total_revenue,
    ROUND((SUM(total_revenue) * 100.0 / (SELECT SUM(revenue) FROM transactions))::NUMERIC, 1) AS pct_of_total_revenue
FROM ranked
GROUP BY CASE WHEN decile = 1 THEN 'Top 10%' ELSE 'Bottom 90%' END
ORDER BY segment;
