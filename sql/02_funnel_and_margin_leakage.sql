-- ============================================================================
-- 02_funnel_and_margin_leakage.sql
-- Order Funnel Outcome Breakdown & Category-Level Margin Leakage Analysis
-- ============================================================================

-- 1. Order Funnel Conversion & Revenue Leakage
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_share,
    ROUND(SUM(net_amount) / 1000000.0, 2) AS net_revenue_inr_millions
FROM fact_orders
GROUP BY order_status
ORDER BY order_count DESC;

-- 2. Category Margin Leakage & Discount Impact (Completed Orders)
SELECT
    p.category,
    COUNT(*) AS completed_orders,
    ROUND(SUM(f.net_amount) / 1000000.0, 2) AS revenue_inr_millions,
    ROUND(100.0 * AVG(f.discount_pct), 1) AS avg_discount_pct,
    ROUND(100.0 * SUM(f.margin_amount) / SUM(f.net_amount), 2) AS net_margin_pct
FROM fact_orders f
JOIN dim_products p ON f.product_id = p.product_id
WHERE f.order_status = 'Completed'
GROUP BY p.category
ORDER BY revenue_inr_millions DESC;

-- 3. Discount Erosion by Acquisition Channel
SELECT
    c.acquisition_channel,
    COUNT(*) AS completed_orders,
    ROUND(100.0 * AVG(f.discount_pct), 2) AS avg_discount_pct,
    ROUND(100.0 * SUM(f.margin_amount) / SUM(f.net_amount), 2) AS net_margin_pct
FROM fact_orders f
JOIN dim_customers c ON f.customer_id = c.customer_id
WHERE f.order_status = 'Completed'
GROUP BY c.acquisition_channel
ORDER BY avg_discount_pct DESC;
