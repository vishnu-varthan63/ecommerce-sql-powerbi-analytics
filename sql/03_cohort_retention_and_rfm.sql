-- ============================================================================
-- 03_cohort_retention_and_rfm.sql
-- Customer Cohort Retention Matrix & NTILE RFM Segmentation
-- ============================================================================

-- 1. RFM Customer Segmentation & Revenue Concentration
WITH customer_agg AS (
    SELECT
        c.customer_id,
        c.tier,
        COUNT(f.order_id) AS frequency,
        SUM(f.net_amount) AS monetary,
        DATEDIFF('2026-10-31', MAX(f.order_date)) AS recency_days
    FROM dim_customers c
    JOIN fact_orders f ON c.customer_id = f.customer_id
    WHERE f.order_status = 'Completed'
    GROUP BY c.customer_id, c.tier
),
rfm_scored AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
        NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
        NTILE(4) OVER (ORDER BY monetary ASC) AS m_score
    FROM customer_agg
),
rfm_segmented AS (
    SELECT
        *,
        CASE
            WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
            WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
            WHEN r_score <= 2 AND m_score >= 3 THEN 'At-Risk High Value'
            ELSE 'Standard / Occasional'
        END AS segment
    FROM rfm_scored
)
SELECT
    segment,
    COUNT(*) AS customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS customer_pct,
    ROUND(SUM(monetary) / 1000000.0, 2) AS revenue_inr_millions,
    ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1) AS revenue_pct
FROM rfm_segmented
GROUP BY segment
ORDER BY revenue_inr_millions DESC;

-- 2. Monthly Cohort Retention (M+0 to M+5 for 2025 Cohorts)
WITH first_order AS (
    SELECT
        customer_id,
        MIN(order_month) AS cohort_month
    FROM fact_orders
    WHERE order_status = 'Completed'
    GROUP BY customer_id
),
cohort_activity AS (
    SELECT
        fo.cohort_month,
        PERIOD_DIFF(
            CAST(REPLACE(f.order_month, '-', '') AS UNSIGNED),
            CAST(REPLACE(fo.cohort_month, '-', '') AS UNSIGNED)
        ) AS month_index,
        COUNT(DISTINCT f.customer_id) AS active_customers
    FROM fact_orders f
    JOIN first_order fo ON f.customer_id = fo.customer_id
    WHERE f.order_status = 'Completed'
      AND fo.cohort_month BETWEEN '2025-01' AND '2025-08'
    GROUP BY fo.cohort_month, month_index
),
cohort_sizes AS (
    SELECT cohort_month, active_customers AS cohort_size
    FROM cohort_activity
    WHERE month_index = 0
)
SELECT
    ca.cohort_month,
    ca.month_index,
    ca.active_customers,
    ROUND(100.0 * ca.active_customers / cs.cohort_size, 1) AS retention_pct
FROM cohort_activity ca
JOIN cohort_sizes cs ON ca.cohort_month = cs.cohort_month
WHERE ca.month_index BETWEEN 0 AND 5
ORDER BY ca.cohort_month, ca.month_index;
