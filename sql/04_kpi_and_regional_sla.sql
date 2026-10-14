-- ============================================================================
-- 04_kpi_and_regional_sla.sql
-- Monthly Executive KPIs (MRR, AOV, Margin %) & Regional 48h Delivery SLA
-- ============================================================================

-- 1. Monthly Revenue (MRR), Active Customers, AOV & Margin %
WITH completed_orders AS (
    SELECT order_month, customer_id, net_amount, margin_amount
    FROM fact_orders
    WHERE order_status = 'Completed'
)
SELECT
    order_month,
    COUNT(*) AS completed_orders,
    COUNT(DISTINCT customer_id) AS active_customers,
    ROUND(SUM(net_amount) / 1000000.0, 2) AS mrr_inr_millions,
    ROUND(AVG(net_amount), 0) AS avg_order_value_inr,
    ROUND(100.0 * SUM(margin_amount) / SUM(net_amount), 2) AS net_margin_pct
FROM completed_orders
GROUP BY order_month
ORDER BY order_month;

-- 2. Regional 48-Hour Delivery SLA Compliance
SELECT
    c.region,
    COUNT(*) AS delivered_orders,
    ROUND(AVG(f.delivery_hours), 1) AS avg_delivery_hours,
    ROUND(100.0 * AVG(f.sla_met), 1) AS sla_compliance_pct
FROM fact_orders f
JOIN dim_customers c ON f.customer_id = c.customer_id
WHERE f.order_status = 'Completed'
GROUP BY c.region
ORDER BY sla_compliance_pct DESC;
