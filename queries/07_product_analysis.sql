-- ============================================================
-- 07. Product Analysis
-- Top products, repeat purchase products, basket analysis
-- ============================================================

-- Top 20 products by revenue
SELECT
    stock_code,
    description,
    COUNT(DISTINCT invoice) AS times_ordered,
    SUM(quantity) AS total_quantity,
    ROUND(SUM(revenue)::NUMERIC, 2) AS total_revenue,
    ROUND(AVG(price)::NUMERIC, 2) AS avg_price
FROM transactions
GROUP BY stock_code, description
ORDER BY total_revenue DESC
LIMIT 20;

-- Products most associated with repeat customers
WITH repeat_customers AS (
    SELECT customer_id
    FROM transactions
    GROUP BY customer_id
    HAVING COUNT(DISTINCT invoice) >= 3
)
SELECT
    t.description,
    COUNT(DISTINCT t.customer_id) AS repeat_buyers,
    COUNT(DISTINCT t.invoice) AS orders,
    ROUND(SUM(t.revenue)::NUMERIC, 2) AS revenue
FROM transactions t
JOIN repeat_customers rc ON t.customer_id = rc.customer_id
WHERE t.description IS NOT NULL
GROUP BY t.description
HAVING COUNT(DISTINCT t.customer_id) >= 20
ORDER BY repeat_buyers DESC
LIMIT 20;

-- Average basket size and value by month
SELECT
    TO_CHAR(invoice_date, 'YYYY-MM') AS month,
    COUNT(DISTINCT invoice) AS total_orders,
    ROUND((COUNT(*)::NUMERIC / COUNT(DISTINCT invoice))::NUMERIC, 1) AS avg_items_per_order,
    ROUND((SUM(revenue) / COUNT(DISTINCT invoice))::NUMERIC, 2) AS avg_order_value
FROM transactions
GROUP BY TO_CHAR(invoice_date, 'YYYY-MM')
ORDER BY month;
