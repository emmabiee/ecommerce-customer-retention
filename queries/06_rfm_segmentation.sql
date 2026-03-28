-- ============================================================
-- 06. RFM Segmentation
-- Recency, Frequency, Monetary scoring for customer segments
-- ============================================================

-- RFM scores (1-5 scale, 5 = best)

WITH last_dataset_date AS (
    SELECT MAX(invoice_date)::DATE AS max_date FROM transactions
),
rfm_raw AS (
    SELECT
        customer_id,
        d.max_date - MAX(invoice_date)::DATE AS recency_days,
        COUNT(DISTINCT invoice) AS frequency,
        ROUND(SUM(revenue)::NUMERIC, 2) AS monetary
    FROM transactions, last_dataset_date d
    GROUP BY customer_id, d.max_date
),
rfm_scored AS (
    SELECT
        customer_id,
        recency_days,
        frequency,
        monetary,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency) AS f_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score
    FROM rfm_raw
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    r_score + f_score + m_score AS rfm_total,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Loyal Customers'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'New Customers'
        WHEN r_score >= 3 AND f_score >= 1 AND m_score >= 2 THEN 'Potential Loyalists'
        WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3 THEN 'At Risk'
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cant Lose Them'
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Lost'
        ELSE 'Needs Attention'
    END AS rfm_segment
FROM rfm_scored
ORDER BY rfm_total DESC;

-- RFM segment summary
WITH last_dataset_date AS (
    SELECT MAX(invoice_date)::DATE AS max_date FROM transactions
),
rfm_raw AS (
    SELECT
        customer_id,
        d.max_date - MAX(invoice_date)::DATE AS recency_days,
        COUNT(DISTINCT invoice) AS frequency,
        SUM(revenue) AS monetary
    FROM transactions, last_dataset_date d
    GROUP BY customer_id, d.max_date
),
rfm_scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frequency) AS f_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score
    FROM rfm_raw
),
rfm_segments AS (
    SELECT *,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Loyal Customers'
            WHEN r_score >= 4 AND f_score <= 2 THEN 'New Customers'
            WHEN r_score >= 3 AND f_score >= 1 AND m_score >= 2 THEN 'Potential Loyalists'
            WHEN r_score <= 2 AND f_score >= 3 AND m_score >= 3 THEN 'At Risk'
            WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cant Lose Them'
            WHEN r_score <= 2 AND f_score <= 2 THEN 'Lost'
            ELSE 'Needs Attention'
        END AS rfm_segment
    FROM rfm_scored
)
SELECT
    rfm_segment,
    COUNT(*) AS customers,
    ROUND((COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ())::NUMERIC, 1) AS pct_customers,
    ROUND(AVG(recency_days)::NUMERIC, 0) AS avg_recency_days,
    ROUND(AVG(frequency)::NUMERIC, 1) AS avg_frequency,
    ROUND(AVG(monetary)::NUMERIC, 2) AS avg_monetary,
    ROUND(SUM(monetary)::NUMERIC, 2) AS total_revenue,
    ROUND((SUM(monetary) * 100.0 / SUM(SUM(monetary)) OVER ())::NUMERIC, 1) AS pct_revenue
FROM rfm_segments
GROUP BY rfm_segment
ORDER BY total_revenue DESC;
