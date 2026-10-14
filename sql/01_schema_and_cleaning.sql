-- ============================================================================
-- 01_schema_and_cleaning.sql (MySQL 8.0+)
-- Star Schema DDL + Raw Order Data Validation & Deduplication
-- ============================================================================

CREATE DATABASE IF NOT EXISTS ecommerce_analytics;
USE ecommerce_analytics;

-- Dimension: Customers
CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id         VARCHAR(20) PRIMARY KEY,
    region              VARCHAR(20) NOT NULL,
    tier                VARCHAR(20) NOT NULL,
    acquisition_channel VARCHAR(30) NOT NULL,
    signup_date         DATE NOT NULL
);

-- Dimension: Products
CREATE TABLE IF NOT EXISTS dim_products (
    product_id  VARCHAR(20) PRIMARY KEY,
    category    VARCHAR(40) NOT NULL,
    unit_price  DECIMAL(10, 2) NOT NULL,
    unit_cost   DECIMAL(10, 2) NOT NULL
);

-- Dimension: Date
CREATE TABLE IF NOT EXISTS dim_date (
    date_key    DATE PRIMARY KEY,
    year        INT NOT NULL,
    quarter     VARCHAR(4) NOT NULL,
    month_num   INT NOT NULL,
    month_name  VARCHAR(15) NOT NULL
);

-- Staging Raw Orders (55,000 raw records)
CREATE TABLE IF NOT EXISTS stg_orders_raw (
    order_id        VARCHAR(25),
    customer_id     VARCHAR(20),
    product_id      VARCHAR(20),
    order_date      DATE,
    quantity        DECIMAL(10, 2),
    discount_pct    DECIMAL(5, 2),
    gross_amount    DECIMAL(12, 2),
    net_amount      DECIMAL(12, 2),
    cogs            DECIMAL(12, 2),
    order_status    VARCHAR(30),
    delivery_hours  DECIMAL(6, 1),
    sla_met         TINYINT
);

-- Data Quality Audit Query (Identifies 1,013 invalid/duplicate records)
SELECT
    COUNT(*) AS total_raw_rows,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS null_customer_rows,
    SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END) AS invalid_qty_rows,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows
FROM stg_orders_raw;

-- Clean Fact Orders Table (53,987 validated orders)
CREATE TABLE IF NOT EXISTS fact_orders AS
WITH ranked_orders AS (
    SELECT
        *,
        DATE_FORMAT(order_date, '%Y-%m') AS order_month,
        ROUND(net_amount - cogs, 2) AS margin_amount,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_date ASC) AS rn
    FROM stg_orders_raw
    WHERE customer_id IS NOT NULL
      AND quantity > 0
)
SELECT
    order_id, customer_id, product_id, order_date, order_month,
    CAST(quantity AS UNSIGNED) AS quantity, discount_pct,
    gross_amount, net_amount, cogs, margin_amount,
    order_status, delivery_hours, sla_met
FROM ranked_orders
WHERE rn = 1;
