"""
Builds synthetic e-commerce dataset (55,000+ raw records), runs cleaning & validation,
loads into SQLite to execute analytical SQL queries, prints verified metrics,
and generates 3 executive dashboard visual PNGs for Project 2.
"""

from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"
DASH_DIR = ROOT / "dashboards"
for d in (RAW_DIR, CLEAN_DIR, DASH_DIR):
    d.mkdir(parents=True, exist_ok=True)


def generate_data(seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)

    # 1. Dim Customers (12,000 customers across 4 regions & 3 tiers)
    n_cust = 12000
    regions = ["South", "West", "North", "East"]
    reg_probs = [0.34, 0.28, 0.24, 0.14]
    tiers = ["Gold", "Silver", "Standard"]
    tier_probs = [0.18, 0.34, 0.48]

    signup_days = rng.integers(0, 680, size=n_cust)
    base_date = pd.Timestamp("2024-01-01")
    signup_dates = [base_date + pd.Timedelta(days=int(d)) for d in signup_days]

    customers = pd.DataFrame({
        "customer_id": [f"CUST-{i:05d}" for i in range(1, n_cust + 1)],
        "region": rng.choice(regions, size=n_cust, p=reg_probs),
        "tier": rng.choice(tiers, size=n_cust, p=tier_probs),
        "acquisition_channel": rng.choice(
            ["Organic", "Paid Search", "Social", "Referral"],
            size=n_cust,
            p=[0.36, 0.30, 0.22, 0.12],
        ),
        "signup_date": pd.to_datetime(signup_dates).strftime("%Y-%m-%d"),
    })

    # 2. Dim Products (120 SKUs across 5 categories)
    categories = ["Electronics", "Fashion", "Home & Living", "Beauty", "Fitness"]
    cat_price = {"Electronics": (1800, 12000), "Fashion": (500, 3200), "Home & Living": (700, 5500), "Beauty": (300, 1800), "Fitness": (600, 4500)}
    cat_margin = {"Electronics": 0.18, "Fashion": 0.42, "Home & Living": 0.35, "Beauty": 0.48, "Fitness": 0.32}

    prod_rows = []
    for i in range(1, 121):
        cat = categories[(i - 1) % len(categories)]
        lo, hi = cat_price[cat]
        price = round(float(rng.uniform(lo, hi)), 2)
        cost = round(price * (1.0 - cat_margin[cat] + rng.uniform(-0.04, 0.04)), 2)
        prod_rows.append({
            "product_id": f"SKU-{i:04d}",
            "category": cat,
            "unit_price": price,
            "unit_cost": cost,
        })
    products = pd.DataFrame(prod_rows)

    # 3. Fact Orders (55,000 raw records with realistic dirtiness: ~1.2% dupes, ~0.8% null/bad qty)
    n_orders = 54200
    # Weight customer repeat propensity by tier so top ~25-30% customers drive 60%+ revenue
    tier_weight = customers["tier"].map({"Gold": 5.5, "Silver": 2.1, "Standard": 0.75}).to_numpy()
    cust_probs = tier_weight / tier_weight.sum()
    chosen_cust_idx = rng.choice(n_cust, size=n_orders, p=cust_probs)
    chosen_prod_idx = rng.integers(0, len(products), size=n_orders)

    cust_signups = pd.to_datetime(customers["signup_date"]).to_numpy()[chosen_cust_idx]
    max_date = np.datetime64("2026-10-31")
    days_avail = np.maximum(1, ((max_date - cust_signups) / np.timedelta64(1, "D")).astype(int))
    order_offset = (rng.random(n_orders) * days_avail).astype(int)
    order_dates = pd.to_datetime(cust_signups) + pd.to_timedelta(order_offset, unit="D")

    qty = rng.choice([1, 2, 3, 4], size=n_orders, p=[0.62, 0.24, 0.10, 0.04])
    unit_prices = products["unit_price"].to_numpy()[chosen_prod_idx]
    unit_costs = products["unit_cost"].to_numpy()[chosen_prod_idx]

    # Discount rate higher on Paid Search & Fashion/Electronics promos causing margin leakage
    channel_arr = customers["acquisition_channel"].to_numpy()[chosen_cust_idx]
    disc_pct = np.where(
        channel_arr == "Paid Search",
        rng.choice([0.0, 0.10, 0.18, 0.25], size=n_orders, p=[0.30, 0.30, 0.25, 0.15]),
        rng.choice([0.0, 0.05, 0.12, 0.20], size=n_orders, p=[0.50, 0.25, 0.17, 0.08]),
    )

    # Funnel stage outcomes
    funnel_stage = rng.choice(
        ["Completed", "Payment_Failed", "Cart_Abandoned", "Returned"],
        size=n_orders,
        p=[0.74, 0.08, 0.11, 0.07],
    )

    # Delivery SLA hours by region (East lags slightly)
    reg_arr = customers["region"].to_numpy()[chosen_cust_idx]
    sla_base = np.where(reg_arr == "East", 52.0, np.where(reg_arr == "North", 44.0, 38.0))
    delivery_hours = np.round(np.maximum(12.0, sla_base + rng.normal(0, 11.0, size=n_orders)), 1)
    sla_met = np.where(funnel_stage == "Completed", (delivery_hours <= 48.0).astype(int), np.nan)

    gross_rev = np.round(qty * unit_prices, 2)
    net_rev = np.round(gross_rev * (1.0 - disc_pct), 2)
    cogs = np.round(qty * unit_costs, 2)

    orders = pd.DataFrame({
        "order_id": [f"ORD-{202400000 + i}" for i in range(1, n_orders + 1)],
        "customer_id": customers["customer_id"].to_numpy()[chosen_cust_idx],
        "product_id": products["product_id"].to_numpy()[chosen_prod_idx],
        "order_date": order_dates.strftime("%Y-%m-%d"),
        "quantity": qty.astype(float),
        "discount_pct": disc_pct,
        "gross_amount": gross_rev,
        "net_amount": net_rev,
        "cogs": cogs,
        "order_status": funnel_stage,
        "delivery_hours": delivery_hours,
        "sla_met": sla_met,
    })

    # Inject realistic raw data quality issues (~800 dupes + ~350 nulls/negative qty)
    dupes = orders.sample(800, random_state=seed)
    orders_raw = pd.concat([orders, dupes], ignore_index=True)
    null_idx = rng.choice(len(orders_raw), size=220, replace=False)
    orders_raw.loc[null_idx[:120], "customer_id"] = None
    orders_raw.loc[null_idx[120:], "quantity"] = -1

    orders_raw.to_csv(RAW_DIR / "raw_orders.csv", index=False)
    customers.to_csv(CLEAN_DIR / "dim_customers.csv", index=False)
    products.to_csv(CLEAN_DIR / "dim_products.csv", index=False)
    return orders_raw, customers, products


def clean_and_load_sqlite(orders_raw: pd.DataFrame, customers: pd.DataFrame, products: pd.DataFrame) -> tuple[pd.DataFrame, sqlite3.Connection]:
    raw_count = len(orders_raw)
    clean = orders_raw.dropna(subset=["customer_id"]).copy()
    clean = clean[clean["quantity"] > 0]
    clean = clean.drop_duplicates(subset=["order_id"], keep="first")

    clean["order_date_dt"] = pd.to_datetime(clean["order_date"])
    clean["order_month"] = clean["order_date_dt"].dt.to_period("M").astype(str)
    clean["margin_amount"] = np.round(clean["net_amount"] - clean["cogs"], 2)

    # Dim Date
    dates = pd.date_range("2024-01-01", "2026-10-31", freq="D")
    dim_date = pd.DataFrame({
        "date_key": dates.strftime("%Y-%m-%d"),
        "year": dates.year,
        "quarter": "Q" + dates.quarter.astype(str),
        "month_num": dates.month,
        "month_name": dates.strftime("%b %Y"),
    })
    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    clean.drop(columns=["order_date_dt"]).to_csv(CLEAN_DIR / "fact_orders.csv", index=False)

    conn = sqlite3.connect(":memory:")
    customers.to_sql("dim_customers", conn, index=False, if_exists="replace")
    products.to_sql("dim_products", conn, index=False, if_exists="replace")
    dim_date.to_sql("dim_date", conn, index=False, if_exists="replace")
    clean.drop(columns=["order_date_dt"]).to_sql("fact_orders", conn, index=False, if_exists="replace")

    print(f"Raw orders: {raw_count:,} | Clean orders: {len(clean):,} | Removed invalid/dupes: {raw_count - len(clean):,}")
    return clean, conn


def run_verified_sql_and_charts(conn: sqlite3.Connection) -> dict:
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8

    # 1. Revenue, Margin & Funnel by Status
    funnel_df = pd.read_sql_query("""
        SELECT
            order_status,
            COUNT(*) AS order_cnt,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_share,
            ROUND(SUM(net_amount) / 1000000.0, 2) AS net_rev_millions
        FROM fact_orders
        GROUP BY order_status
        ORDER BY order_cnt DESC;
    """, conn)

    # 2. Monthly Revenue & AOV Trend (Completed orders)
    monthly_df = pd.read_sql_query("""
        WITH completed AS (
            SELECT order_month, net_amount, margin_amount, customer_id
            FROM fact_orders
            WHERE order_status = 'Completed'
        )
        SELECT
            order_month,
            COUNT(*) AS orders,
            COUNT(DISTINCT customer_id) AS active_customers,
            ROUND(SUM(net_amount) / 1000000.0, 2) AS revenue_m,
            ROUND(AVG(net_amount), 0) AS aov,
            ROUND(100.0 * SUM(margin_amount) / SUM(net_amount), 2) AS margin_pct
        FROM completed
        GROUP BY order_month
        ORDER BY order_month;
    """, conn)

    # 3. Category Margin Leakage (Discount vs Margin)
    cat_df = pd.read_sql_query("""
        SELECT
            p.category,
            COUNT(*) AS completed_orders,
            ROUND(SUM(f.net_amount) / 1000000.0, 2) AS revenue_m,
            ROUND(100.0 * AVG(f.discount_pct), 1) AS avg_discount_pct,
            ROUND(100.0 * SUM(f.margin_amount) / SUM(f.net_amount), 2) AS net_margin_pct
        FROM fact_orders f
        JOIN dim_products p ON f.product_id = p.product_id
        WHERE f.order_status = 'Completed'
        GROUP BY p.category
        ORDER BY revenue_m DESC;
    """, conn)

    # 4. RFM Segmentation & Revenue Concentration
    rfm_df = pd.read_sql_query("""
        WITH cust_agg AS (
            SELECT
                c.customer_id,
                c.tier,
                COUNT(f.order_id) AS freq,
                SUM(f.net_amount) AS monetary,
                CAST(julianday('2026-10-31') - julianday(MAX(f.order_date)) AS INTEGER) AS recency_days
            FROM dim_customers c
            JOIN fact_orders f ON c.customer_id = f.customer_id
            WHERE f.order_status = 'Completed'
            GROUP BY c.customer_id, c.tier
        ),
        scored AS (
            SELECT *,
                NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
                NTILE(4) OVER (ORDER BY freq ASC) AS f_score,
                NTILE(4) OVER (ORDER BY monetary ASC) AS m_score
            FROM cust_agg
        ),
        segmented AS (
            SELECT *,
                CASE
                    WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
                    WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Customers'
                    WHEN r_score <= 2 AND m_score >= 3 THEN 'At-Risk High Value'
                    ELSE 'Standard / Occasional'
                END AS segment
            FROM scored
        )
        SELECT
            segment,
            COUNT(*) AS customers,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS cust_pct,
            ROUND(SUM(monetary) / 1000000.0, 2) AS rev_millions,
            ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1) AS rev_pct
        FROM segmented
        GROUP BY segment
        ORDER BY rev_millions DESC;
    """, conn)

    # 5. Regional SLA Compliance
    sla_df = pd.read_sql_query("""
        SELECT
            c.region,
            COUNT(*) AS delivered_orders,
            ROUND(AVG(f.delivery_hours), 1) AS avg_delivery_hrs,
            ROUND(100.0 * AVG(f.sla_met), 1) AS sla_compliance_pct
        FROM fact_orders f
        JOIN dim_customers c ON f.customer_id = c.customer_id
        WHERE f.order_status = 'Completed'
        GROUP BY c.region
        ORDER BY sla_compliance_pct DESC;
    """, conn)

    # 6. Cohort Retention (6-month window for 2025 cohorts)
    cohort_df = pd.read_sql_query("""
        WITH first_ord AS (
            SELECT customer_id, MIN(order_month) AS cohort_month
            FROM fact_orders
            WHERE order_status = 'Completed'
            GROUP BY customer_id
        ),
        activity AS (
            SELECT
                fo.cohort_month,
                (CAST(substr(f.order_month, 1, 4) AS INT) - CAST(substr(fo.cohort_month, 1, 4) AS INT)) * 12
                + (CAST(substr(f.order_month, 6, 2) AS INT) - CAST(substr(fo.cohort_month, 6, 2) AS INT)) AS month_idx,
                COUNT(DISTINCT f.customer_id) AS active_users
            FROM fact_orders f
            JOIN first_ord fo ON f.customer_id = fo.customer_id
            WHERE f.order_status = 'Completed'
              AND fo.cohort_month BETWEEN '2025-01' AND '2025-08'
            GROUP BY fo.cohort_month, month_idx
        ),
        cohort_size AS (
            SELECT cohort_month, active_users AS m0_users
            FROM activity WHERE month_idx = 0
        )
        SELECT
            a.cohort_month,
            a.month_idx,
            ROUND(100.0 * a.active_users / cs.m0_users, 1) AS retention_pct
        FROM activity a
        JOIN cohort_size cs ON a.cohort_month = cs.cohort_month
        WHERE a.month_idx BETWEEN 0 AND 5
        ORDER BY a.cohort_month, a.month_idx;
    """, conn)

    # ---- CHART 1: Executive Overview (Monthly Trend + Category Margin) ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8), dpi=160)
    tail_m = monthly_df.tail(15)
    ax1.plot(tail_m["order_month"], tail_m["revenue_m"], marker="o", color="#1E3A6D", linewidth=2.2)
    ax1.fill_between(range(len(tail_m)), tail_m["revenue_m"], color="#DBEAFE", alpha=0.5)
    ax1.set_title("Monthly Completed Revenue (INR Millions)", fontweight="bold", color="#1E3A6D")
    ax1.set_xticks(range(0, len(tail_m), 3))
    ax1.set_xticklabels(tail_m["order_month"].iloc[::3], rotation=25)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    bars = ax2.barh(cat_df["category"], cat_df["net_margin_pct"], color=["#DC2626" if m < 15 else "#059669" for m in cat_df["net_margin_pct"]])
    ax2.set_title("Net Margin % by Category (Margin Leakage Check)", fontweight="bold", color="#1E3A6D")
    ax2.set_xlabel("Net Margin %")
    ax2.set_xlim(0, max(cat_df["net_margin_pct"]) * 1.25)
    for b, disc in zip(bars, cat_df["avg_discount_pct"]):
        ax2.text(b.get_width() + 0.6, b.get_y() + b.get_height()/2, f"{b.get_width():.1f}% (Avg Disc: {disc:.1f}%)", va="center", fontsize=8.5)
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(DASH_DIR / "01_executive_revenue_margin.png")
    plt.close()

    # ---- CHART 2: RFM Concentration & Cohort Retention Heatmap ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8), dpi=160)
    x = np.arange(len(rfm_df))
    w = 0.36
    ax1.bar(x - w/2, rfm_df["cust_pct"], width=w, label="% of Customers", color="#94A3B8")
    ax1.bar(x + w/2, rfm_df["rev_pct"], width=w, label="% of Revenue", color="#1D4ED8")
    ax1.set_xticks(x)
    ax1.set_xticklabels(rfm_df["segment"], rotation=15, fontsize=8.5)
    ax1.set_title("RFM Customer vs. Revenue Concentration", fontweight="bold", color="#1E3A6D")
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.legend()
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    piv = cohort_df.pivot(index="cohort_month", columns="month_idx", values="retention_pct")
    im = ax2.imshow(piv.fillna(0).to_numpy(), cmap="Blues", aspect="auto", vmin=0, vmax=100)
    ax2.set_title("Monthly Cohort Retention Heatmap (%)", fontweight="bold", color="#1E3A6D")
    ax2.set_xticks(range(len(piv.columns)))
    ax2.set_xticklabels([f"M+{c}" for c in piv.columns])
    ax2.set_yticks(range(len(piv.index)))
    ax2.set_yticklabels(piv.index, fontsize=8)
    for r in range(len(piv.index)):
        for c in range(len(piv.columns)):
            val = piv.iloc[r, c]
            if pd.notna(val):
                ax2.text(c, r, f"{val:.0f}%", ha="center", va="center", fontsize=7.5, color="white" if val > 55 else "#1E293B")
    plt.tight_layout()
    plt.savefig(DASH_DIR / "02_rfm_and_cohort_retention.png")
    plt.close()

    # ---- CHART 3: Funnel Breakdown & Regional SLA ----
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.6), dpi=160)
    f_colors = ["#059669", "#F59E0B", "#EF4444", "#6B7280"]
    bars1 = ax1.bar(funnel_df["order_status"], funnel_df["pct_share"], color=f_colors[:len(funnel_df)])
    ax1.set_title("Order Funnel Outcome Breakdown (%)", fontweight="bold", color="#1E3A6D")
    ax1.set_ylim(0, 90)
    for b in bars1:
        ax1.text(b.get_x() + b.get_width()/2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=9)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    bars2 = ax2.bar(sla_df["region"], sla_df["sla_compliance_pct"], color=["#059669" if s >= 70 else "#DC2626" for s in sla_df["sla_compliance_pct"]])
    ax2.set_title("Regional 48h Delivery SLA Compliance (%)", fontweight="bold", color="#1E3A6D")
    ax2.set_ylim(0, 100)
    for b, hrs in zip(bars2, sla_df["avg_delivery_hrs"]):
        ax2.text(b.get_x() + b.get_width()/2, b.get_height() + 1.5, f"{b.get_height():.1f}%\n({hrs}h)", ha="center", fontsize=8.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(DASH_DIR / "03_funnel_and_regional_sla.png")
    plt.close()

    print("\n--- VERIFIED SQL RESULTS ---")
    print("FUNNEL:\n", funnel_df.to_string(index=False))
    print("\nCATEGORY:\n", cat_df.to_string(index=False))
    print("\nRFM:\n", rfm_df.to_string(index=False))
    print("\nREGIONAL SLA:\n", sla_df.to_string(index=False))
    print("\nLATEST 3 MONTHS:\n", monthly_df.tail(3).to_string(index=False))
    return {"funnel": funnel_df, "cat": cat_df, "rfm": rfm_df, "sla": sla_df, "monthly": monthly_df}


if __name__ == "__main__":
    raw, cust, prod = generate_data()
    _, conn = clean_and_load_sqlite(raw, cust, prod)
    run_verified_sql_and_charts(conn)
