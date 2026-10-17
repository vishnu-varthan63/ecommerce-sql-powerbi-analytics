# Power BI Star Schema Data Model & DAX Measures

## 1. Star Schema Architecture
The Power BI semantic model loads the 4 cleaned tables in [data/clean/](../data/clean/) with `1:Many` single-direction relationships flowing from dimensions to `fact_orders`:

```mermaid
erDiagram
    dim_customers ||--o{ fact_orders : "customer_id (1:M)"
    dim_products  ||--o{ fact_orders : "product_id (1:M)"
    dim_date      ||--o{ fact_orders : "date_key -> order_date (1:M)"

    dim_customers {
        string customer_id PK
        string region
        string tier
        string acquisition_channel
        date signup_date
    }
    dim_products {
        string product_id PK
        string category
        float unit_price
        float unit_cost
    }
    dim_date {
        date date_key PK
        int year
        string quarter
        int month_num
        string month_name
    }
    fact_orders {
        string order_id PK
        string customer_id FK
        string product_id FK
        date order_date FK
        int quantity
        float discount_pct
        float net_amount
        float margin_amount
        string order_status
        float delivery_hours
        int sla_met
    }
```

---

## 2. Core DAX Measures

```dax
-- 1. Completed Net Revenue (MRR in monthly context)
Completed Revenue =
CALCULATE(
    SUM(fact_orders[net_amount]),
    fact_orders[order_status] = "Completed"
)

-- 2. Monthly Recurring / Monthly Run-Rate Revenue (MRR)
MRR =
CALCULATE(
    [Completed Revenue],
    DATESMTD(dim_date[date_key])
)

-- 3. Average Order Value (AOV)
AOV =
DIVIDE(
    [Completed Revenue],
    CALCULATE(
        DISTINCTCOUNT(fact_orders[order_id]),
        fact_orders[order_status] = "Completed"
    ),
    0
)

-- 4. Net Margin %
Net Margin % =
DIVIDE(
    CALCULATE(SUM(fact_orders[margin_amount]), fact_orders[order_status] = "Completed"),
    [Completed Revenue],
    0
)

-- 5. Active Customers (Current Period)
Active Customers =
CALCULATE(
    DISTINCTCOUNT(fact_orders[customer_id]),
    fact_orders[order_status] = "Completed"
)

-- 6. Monthly Customer Churn Rate % (Prior-month buyers inactive in current month)
Monthly Churn Rate % =
VAR CurrentBuyers =
    CALCULATETABLE(
        VALUES(fact_orders[customer_id]),
        fact_orders[order_status] = "Completed"
    )
VAR PriorBuyers =
    CALCULATETABLE(
        VALUES(fact_orders[customer_id]),
        fact_orders[order_status] = "Completed",
        PREVIOUSMONTH(dim_date[date_key])
    )
VAR Churned = COUNTROWS(EXCEPT(PriorBuyers, CurrentBuyers))
RETURN
    DIVIDE(Churned, COUNTROWS(PriorBuyers), 0)

-- 7. Regional 48-Hour SLA Compliance %
SLA Compliance % =
DIVIDE(
    CALCULATE(SUM(fact_orders[sla_met]), fact_orders[order_status] = "Completed"),
    CALCULATE(COUNTROWS(fact_orders), fact_orders[order_status] = "Completed"),
    0
)
```

---

## 3. Three-Page Executive Dashboard Blueprint
1. **Page 1 — Executive Revenue & Margin Overview:** KPI Cards (`Completed Revenue`, `AOV`, `Net Margin %`, `Active Customers`), Monthly Revenue Trend, Category Margin vs. Average Discount Bar Chart ([01_executive_revenue_margin.png](../dashboards/01_executive_revenue_margin.png)).
2. **Page 2 — Customer Retention & RFM Concentration:** RFM Segment Revenue vs. Customer Share Clustered Column Chart, Monthly Cohort Retention Heatmap ([02_rfm_and_cohort_retention.png](../dashboards/02_rfm_and_cohort_retention.png)).
3. **Page 3 — Funnel Leakage & Regional SLA Operations:** Order Funnel Breakdown (`Completed`, `Cart_Abandoned`, `Payment_Failed`, `Returned`) and Regional 48h SLA Compliance ([03_funnel_and_regional_sla.png](../dashboards/03_funnel_and_regional_sla.png)).
