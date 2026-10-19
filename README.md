# E-Commerce Revenue, Retention & Funnel Analytics (SQL & Power BI)

**Role:** Business / Data Analyst | **Tech Stack:** MySQL (CTEs, Joins, Window Functions), Power BI (Star Schema, DAX), Python (Data Generation & Charting)

> *Note: Dataset (`55,000` raw records → `53,987` clean orders) is synthetically generated with realistic data quality anomalies for portfolio demonstration.*

---

## 1. Executive Summary & Business Impact
This project diagnoses revenue stagnation, category margin leakage, customer concentration, and regional delivery SLA bottlenecks across **53,987 validated e-commerce orders** (`₹172.62M` completed net revenue).

### Key Verified Findings
- **Data Cleaning:** Audited `55,000` raw records; removed **1,013 duplicates, null customer IDs, and negative quantities** before loading the Star Schema.
- **RFM Concentration:** Top **31.0% ("Champions")** generate **60.3% (`₹104.09M`)** of total completed revenue; **446 At-Risk High-Value** customers represent `₹7.71M` in churn risk.
- **Margin Leakage:** **Electronics** drives the largest revenue (`₹69.83M`) at only **11.73% net margin**, vs. **43.52%** in Beauty and **37.77%** in Fashion.
- **Funnel Drop-Offs:** **10.94%** Cart Abandonment (`₹25.60M`) and **8.01%** Payment Failures (`₹18.96M`) represent `₹44.56M` in recoverable demand.
- **Logistics Bottleneck:** **East region** achieves just **36.5%** 48-hour SLA compliance (`51.9h` avg) compared to **82.6%** in West.

---

## 2. Dashboard Previews

### Page 1: Monthly Revenue Trend & Category Margin Leakage
![Executive Revenue and Margin](./dashboards/01_executive_revenue_margin.png)

### Page 2: RFM Revenue Concentration & Cohort Retention Heatmap
![RFM and Cohort Retention](./dashboards/02_rfm_and_cohort_retention.png)

### Page 3: Order Funnel Breakdown & Regional SLA Compliance
![Funnel and Regional SLA](./dashboards/03_funnel_and_regional_sla.png)

---

## 3. Repository Structure

| Component | Description | Link |
| :--- | :--- | :--- |
| **SQL: Schema & Cleaning** | Star Schema DDL, data quality audit, `ROW_NUMBER()` deduplication | [01_schema_and_cleaning.sql](./sql/01_schema_and_cleaning.sql) |
| **SQL: Funnel & Margin** | Funnel conversion share, category margin leakage, channel discounts | [02_funnel_and_margin_leakage.sql](./sql/02_funnel_and_margin_leakage.sql) |
| **SQL: Cohort & RFM** | `NTILE(4)` RFM segmentation and monthly cohort retention matrix | [03_cohort_retention_and_rfm.sql](./sql/03_cohort_retention_and_rfm.sql) |
| **SQL: KPIs & Regional SLA** | Monthly MRR/AOV trend and regional 48h delivery SLA compliance | [04_kpi_and_regional_sla.sql](./sql/04_kpi_and_regional_sla.sql) |
| **Power BI Model & DAX** | Star Schema Mermaid ERD + DAX measures (MRR, AOV, Churn, SLA %) | [star_schema_and_dax_measures.md](./powerbi/star_schema_and_dax_measures.md) |
| **Executive Report** | KPI definitions, verified findings, limitations, recommendations | [Executive_Analytics_Report.md](./reports/Executive_Analytics_Report.md) |
| **Reproducible Pipeline** | Python script generating raw/clean CSVs, SQL verification & charts | [build_ecommerce_project.py](./scripts/build_ecommerce_project.py) |
| **Clean Star Schema CSVs** | Ready to load directly into Power BI (`fact_orders`, `dim_*`) | [data/clean/](./data/clean/) |
