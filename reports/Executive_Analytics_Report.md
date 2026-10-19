# Executive Business Analytics Report: E-Commerce Revenue, Retention & Funnel Diagnostics
**Author:** Vishnuvarthan Senthilkumar | **Dataset:** 55,000 Raw Records → **53,987 Validated Orders** (Synthetic E-Commerce Dataset, Jan 2024 – Oct 2026)

---

## 1. Business Problem
Leadership observed flat recent monthly revenue (`₹8.36M` in Aug 2026 → `₹8.01M` in Oct 2026), rising promotional discounting, and growing customer complaints around late deliveries. This analysis answers four executive questions using **SQL** and **Power BI Star Schema** modeling:
1. Where are orders leaking across the checkout-to-delivery funnel?
2. Which product categories suffer the sharpest margin erosion?
3. How concentrated is revenue across customer segments (RFM & Cohort Retention)?
4. Which fulfillment regions are breaching the 48-hour delivery SLA?

---

## 2. KPI Definitions

| KPI | Formula / Definition |
| :--- | :--- |
| **Completed Revenue (MRR)** | Sum of `net_amount` for orders with `order_status = 'Completed'` in a given month |
| **AOV (Average Order Value)** | `Completed Revenue / Completed Orders` |
| **Net Margin %** | `(Net Revenue - COGS) / Net Revenue` on Completed orders |
| **SLA Compliance %** | `% of Completed Orders` delivered within `<= 48.0 hours` |
| **RFM Segments** | Scored via `NTILE(4)` quartiles on Recency, Frequency, and Monetary spend |

---

## 3. Data Cleaning & Validation Summary
Before analysis, `01_schema_and_cleaning.sql` and `build_ecommerce_project.py` audited `55,000` raw records:
- Removed **800 duplicate `order_id` records** (`ROW_NUMBER()` deduplication).
- Removed **213 invalid rows** (`120` null `customer_id`, `100` negative `quantity` values — with slight overlap across corrupted rows; total **1,013 records removed**).
- Final clean analytical dataset: **53,987 unique orders** across **12,000 customers** and **120 SKUs**.

---

## 4. Key Findings (Verified SQL Outputs)

### Finding 1: 25.9% of Funnel Volume Fails to Convert to Net Revenue
- **Completed:** `39,994` orders (**74.08%** | `₹172.62M`)
- **Cart Abandoned:** `5,905` orders (**10.94%** | `₹25.60M` unrealized demand)
- **Payment Failed:** `4,322` orders (**8.01%** | `₹18.96M` lost at gateway)
- **Returned:** `3,766` orders (**6.98%** | `₹16.20M` reversed revenue)

### Finding 2: Electronics Drives 40.5% of Revenue (`₹69.83M`) at Just `11.73%` Net Margin
- `Electronics`: `₹69.83M` revenue | `6.9%` avg discount | **`11.73%` net margin**
- `Home & Living`: `₹37.66M` revenue | `6.7%` avg discount | `30.59%` net margin
- `Fitness`: `₹27.05M` revenue | `6.6%` avg discount | `27.07%` net margin
- `Fashion`: `₹25.38M` revenue | `6.6%` avg discount | `37.77%` net margin
- `Beauty`: `₹12.70M` revenue | `6.7%` avg discount | **`43.52%` net margin**

### Finding 3: Top 31.0% ("Champions") Generate 60.3% of Total Revenue
- **Champions:** `3,169` customers (**31.0%**) → **`₹104.09M` (60.3% revenue share)**
- **Loyal Customers:** `1,935` customers (`18.9%`) → `₹36.73M` (`21.3%`)
- **Standard / Occasional:** `4,672` customers (`45.7%`) → `₹24.09M` (`14.0%`)
- **At-Risk High Value:** `446` customers (`4.4%`) → **`₹7.71M` (4.5%)** currently lapsing!
- Cohort retention stabilizes around **13%–22%** from M+1 through M+5, indicating weak second-purchase onboarding outside the Gold/Champion tier.

### Finding 4: East Region Breaches 48-Hour Delivery SLA (`36.5%` Compliance)
- **West:** `82.6%` compliance (`37.9h` avg)
- **South:** `82.0%` compliance (`38.0h` avg)
- **North:** `65.2%` compliance (`44.0h` avg)
- **East:** **`36.5%` compliance (`51.9h` avg)** — major regional carrier bottleneck.

---

## 5. Strategic Recommendations
1. **Cap Paid-Search Discounts on Low-Margin Electronics:** Shift promo budgets toward high-margin bundles (`Beauty 43.5%` + `Fashion 37.8%`) and restrict `>15%` discounts on Electronics to protect contribution margin.
2. **Win-Back Campaign for 446 At-Risk High-Value Customers (`₹7.71M`):** Trigger automated tiered loyalty vouchers at 45 days of inactivity to prevent churn among historical high-spenders.
3. **Gateway Retry & Abandoned-Cart Recovery:** Adding instant UPI/wallet fallback on `Payment_Failed` (`8.01%`) and 1-hour cart reminders (`10.94%`) targets `₹44.56M` in recoverable pipeline.
4. **East Region 3PL Rebalancing:** Re-route East zone inventory to a secondary regional hub or onboard an alternate regional carrier to raise SLA compliance from `36.5%` toward `75%+`.

---

## 6. Data Limitations
- Dataset is **synthetically generated** (`seed=42`) to model realistic e-commerce distributions and data quality anomalies without exposing proprietary company data.
- Shipping cost and payment-gateway transaction fees are excluded from COGS, so `net_margin_pct` reflects gross product margin net of customer discounts.
