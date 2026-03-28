"""
E-commerce Customer Retention Analysis
=======================================
Loads the Online Retail II dataset, runs SQL analysis queries via SQLite
(queries written in PostgreSQL syntax are adapted here for local execution),
and exports Tableau-ready CSV files.

To run: python run_analysis.py

Note: The .sql files in queries/ use PostgreSQL syntax for portfolio purposes.
This script adapts the logic for local SQLite execution and exports results.
"""

import pandas as pd
import sqlite3
import os
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
EXPORT_DIR = BASE_DIR / "exports"
EXPORT_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "retail.db"
EXCEL_PATH = DATA_DIR / "online_retail_II.xlsx"


def setup_database():
    """Load Excel data, clean it, and create SQLite database."""
    print("Loading dataset...")
    df = pd.read_excel(EXCEL_PATH)

    # Clean
    df = df.dropna(subset=["Customer ID"])
    df["Customer ID"] = df["Customer ID"].astype(int)
    df = df[~df["Invoice"].astype(str).str.startswith("C")]
    df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]
    df["Revenue"] = df["Quantity"] * df["Price"]

    # Rename columns for SQL friendliness
    df = df.rename(columns={
        "Invoice": "invoice",
        "StockCode": "stock_code",
        "Description": "description",
        "Quantity": "quantity",
        "InvoiceDate": "invoice_date",
        "Price": "price",
        "Customer ID": "customer_id",
        "Country": "country",
        "Revenue": "revenue",
    })

    print(f"  Cleaned: {len(df):,} rows, {df['customer_id'].nunique():,} customers")

    conn = sqlite3.connect(DB_PATH)

    # Transactions table
    df.to_sql("transactions", conn, if_exists="replace", index=False)

    # Customers summary table
    customers = df.groupby("customer_id").agg(
        first_purchase=("invoice_date", "min"),
        last_purchase=("invoice_date", "max"),
        total_orders=("invoice", "nunique"),
        total_items=("quantity", "sum"),
        total_revenue=("revenue", "sum"),
        country=("country", "first"),
    ).reset_index()
    customers.to_sql("customers", conn, if_exists="replace", index=False)

    # Products summary table
    products = df.groupby("stock_code").agg(
        description=("description", "first"),
        times_sold=("invoice", "nunique"),
        total_quantity=("quantity", "sum"),
        total_revenue=("revenue", "sum"),
        avg_price=("price", "mean"),
    ).reset_index()
    products.to_sql("products", conn, if_exists="replace", index=False)

    conn.close()
    print(f"  Database created: {DB_PATH}")
    return df


def export_overview(conn):
    """01. Business overview metrics."""
    print("\n01. Business Overview")

    # Monthly trend
    df = pd.read_sql("""
        SELECT
            STRFTIME('%Y-%m', invoice_date) AS month,
            COUNT(DISTINCT customer_id) AS active_customers,
            COUNT(DISTINCT invoice) AS orders,
            ROUND(SUM(revenue), 2) AS revenue,
            ROUND(SUM(revenue) / COUNT(DISTINCT invoice), 2) AS avg_order_value
        FROM transactions
        GROUP BY STRFTIME('%Y-%m', invoice_date)
        ORDER BY month
    """, conn)
    df.to_csv(EXPORT_DIR / "monthly_trend.csv", index=False)
    print(f"  Exported monthly_trend.csv ({len(df)} rows)")

    # Country breakdown
    df = pd.read_sql("""
        SELECT
            country,
            COUNT(DISTINCT customer_id) AS customers,
            COUNT(DISTINCT invoice) AS orders,
            ROUND(SUM(revenue), 2) AS revenue
        FROM transactions
        GROUP BY country
        ORDER BY revenue DESC
        LIMIT 10
    """, conn)
    df.to_csv(EXPORT_DIR / "revenue_by_country.csv", index=False)
    print(f"  Exported revenue_by_country.csv ({len(df)} rows)")


def export_cohort(conn):
    """02. Cohort analysis."""
    print("\n02. Cohort Analysis")

    df = pd.read_sql("""
        WITH customer_cohort AS (
            SELECT
                customer_id,
                STRFTIME('%Y-%m', MIN(invoice_date)) AS cohort_month
            FROM transactions
            GROUP BY customer_id
        ),
        customer_activity AS (
            SELECT
                t.customer_id,
                cc.cohort_month,
                STRFTIME('%Y-%m', t.invoice_date) AS activity_month,
                (CAST(STRFTIME('%Y', t.invoice_date) AS INT) - CAST(SUBSTR(cc.cohort_month, 1, 4) AS INT)) * 12
                + (CAST(STRFTIME('%m', t.invoice_date) AS INT) - CAST(SUBSTR(cc.cohort_month, 6, 2) AS INT)) AS month_offset
            FROM transactions t
            JOIN customer_cohort cc ON t.customer_id = cc.customer_id
        )
        SELECT
            cohort_month,
            month_offset,
            COUNT(DISTINCT customer_id) AS customers
        FROM customer_activity
        WHERE month_offset >= 0 AND month_offset <= 12
        GROUP BY cohort_month, month_offset
        ORDER BY cohort_month, month_offset
    """, conn)

    # Calculate retention rates
    cohort_sizes = df[df["month_offset"] == 0].set_index("cohort_month")["customers"]
    df["cohort_size"] = df["cohort_month"].map(cohort_sizes)
    df["retention_pct"] = round(df["customers"] / df["cohort_size"] * 100, 1)

    df.to_csv(EXPORT_DIR / "cohort_analysis.csv", index=False)
    print(f"  Exported cohort_analysis.csv ({len(df)} rows)")

    # Pivot for Tableau heatmap
    pivot = df.pivot(index="cohort_month", columns="month_offset", values="retention_pct")
    pivot.to_csv(EXPORT_DIR / "cohort_heatmap.csv")
    print(f"  Exported cohort_heatmap.csv")


def export_retention(conn):
    """03. Retention rates."""
    print("\n03. Retention Analysis")

    df = pd.read_sql("""
        WITH monthly_active AS (
            SELECT DISTINCT
                customer_id,
                STRFTIME('%Y-%m', invoice_date) AS active_month
            FROM transactions
        )
        SELECT
            m1.active_month AS current_month,
            COUNT(DISTINCT m1.customer_id) AS active_customers,
            COUNT(DISTINCT m2.customer_id) AS retained_next_month
        FROM monthly_active m1
        LEFT JOIN monthly_active m2
            ON m1.customer_id = m2.customer_id
            AND m2.active_month = STRFTIME('%Y-%m', DATE(m1.active_month || '-01', '+1 month'))
        GROUP BY m1.active_month
        ORDER BY m1.active_month
    """, conn)
    df["retention_rate_pct"] = round(df["retained_next_month"] / df["active_customers"] * 100, 1)
    df.to_csv(EXPORT_DIR / "monthly_retention.csv", index=False)
    print(f"  Exported monthly_retention.csv ({len(df)} rows)")

    # Customer segments
    df = pd.read_sql("""
        SELECT
            CASE
                WHEN total_orders = 1 THEN '1. One-time'
                WHEN total_orders BETWEEN 2 AND 3 THEN '2. 2-3 orders'
                WHEN total_orders BETWEEN 4 AND 10 THEN '3. 4-10 orders'
                ELSE '4. 10+ orders'
            END AS customer_segment,
            COUNT(*) AS customer_count,
            ROUND(AVG(total_revenue), 2) AS avg_lifetime_revenue,
            ROUND(SUM(total_revenue), 2) AS segment_total_revenue
        FROM customers
        GROUP BY customer_segment
        ORDER BY customer_segment
    """, conn)
    total_customers = df["customer_count"].sum()
    total_revenue = df["segment_total_revenue"].sum()
    df["pct_of_customers"] = round(df["customer_count"] / total_customers * 100, 1)
    df["pct_of_revenue"] = round(df["segment_total_revenue"] / total_revenue * 100, 1)
    df.to_csv(EXPORT_DIR / "customer_segments.csv", index=False)
    print(f"  Exported customer_segments.csv ({len(df)} rows)")


def export_churn(conn):
    """04. Churn analysis."""
    print("\n04. Churn Analysis")

    df = pd.read_sql("""
        WITH max_date AS (SELECT MAX(invoice_date) AS d FROM transactions)
        SELECT
            customer_id,
            country,
            total_orders,
            total_revenue,
            last_purchase,
            CAST(JULIANDAY((SELECT d FROM max_date)) - JULIANDAY(last_purchase) AS INT) AS days_since_last,
            CASE
                WHEN JULIANDAY((SELECT d FROM max_date)) - JULIANDAY(last_purchase) <= 30 THEN 'Active'
                WHEN JULIANDAY((SELECT d FROM max_date)) - JULIANDAY(last_purchase) <= 90 THEN 'At Risk'
                ELSE 'Churned'
            END AS customer_status
        FROM customers
    """, conn)
    df.to_csv(EXPORT_DIR / "customer_status.csv", index=False)

    summary = df.groupby("customer_status").agg(
        customer_count=("customer_id", "count"),
        avg_revenue=("total_revenue", "mean"),
        total_revenue=("total_revenue", "sum"),
        avg_orders=("total_orders", "mean"),
    ).round(2).reset_index()
    summary.to_csv(EXPORT_DIR / "churn_summary.csv", index=False)
    print(f"  Exported customer_status.csv ({len(df)} rows)")
    print(f"  Exported churn_summary.csv ({len(summary)} rows)")


def export_clv(conn):
    """05. Customer lifetime value."""
    print("\n05. Customer Lifetime Value")

    df = pd.read_sql("""
        SELECT
            customer_id,
            COUNT(DISTINCT invoice) AS total_orders,
            ROUND(SUM(revenue), 2) AS total_revenue,
            ROUND(SUM(revenue) / COUNT(DISTINCT invoice), 2) AS avg_order_value,
            ROUND(JULIANDAY(MAX(invoice_date)) - JULIANDAY(MIN(invoice_date)), 0) AS lifespan_days
        FROM transactions
        GROUP BY customer_id
    """, conn)
    df["lifespan_months"] = (df["lifespan_days"] / 30).clip(lower=1).round(1)
    df["orders_per_month"] = (df["total_orders"] / df["lifespan_months"]).round(2)
    df["projected_annual_clv"] = (df["avg_order_value"] * df["orders_per_month"] * 12).round(2)

    # CLV deciles
    df["clv_decile"] = pd.qcut(df["total_revenue"], 10, labels=False, duplicates="drop") + 1
    df.to_csv(EXPORT_DIR / "customer_clv.csv", index=False)
    print(f"  Exported customer_clv.csv ({len(df)} rows)")

    # Decile summary
    deciles = df.groupby("clv_decile").agg(
        customers=("customer_id", "count"),
        min_revenue=("total_revenue", "min"),
        max_revenue=("total_revenue", "max"),
        avg_revenue=("total_revenue", "mean"),
        total_revenue=("total_revenue", "sum"),
    ).round(2).reset_index()
    deciles["pct_of_total"] = (deciles["total_revenue"] / deciles["total_revenue"].sum() * 100).round(1)
    deciles.to_csv(EXPORT_DIR / "clv_deciles.csv", index=False)
    print(f"  Exported clv_deciles.csv ({len(deciles)} rows)")


def export_rfm(conn):
    """06. RFM segmentation."""
    print("\n06. RFM Segmentation")

    df = pd.read_sql("""
        WITH max_date AS (SELECT MAX(invoice_date) AS d FROM transactions)
        SELECT
            customer_id,
            CAST(JULIANDAY((SELECT d FROM max_date)) - JULIANDAY(MAX(invoice_date)) AS INT) AS recency_days,
            COUNT(DISTINCT invoice) AS frequency,
            ROUND(SUM(revenue), 2) AS monetary
        FROM transactions
        GROUP BY customer_id
    """, conn)

    # Score 1-5
    df["r_score"] = pd.qcut(df["recency_days"], 5, labels=[5, 4, 3, 2, 1], duplicates="drop").astype(int)
    df["f_score"] = pd.qcut(df["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    df["m_score"] = pd.qcut(df["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    df["rfm_total"] = df["r_score"] + df["f_score"] + df["m_score"]

    # Segment labels
    def rfm_segment(row):
        r, f, m = row["r_score"], row["f_score"], row["m_score"]
        if r >= 4 and f >= 4 and m >= 4:
            return "Champions"
        elif r >= 3 and f >= 3 and m >= 3:
            return "Loyal Customers"
        elif r >= 4 and f <= 2:
            return "New Customers"
        elif r >= 3 and f >= 1 and m >= 2:
            return "Potential Loyalists"
        elif r <= 2 and f >= 3 and m >= 3:
            return "At Risk"
        elif r <= 2 and f >= 4 and m >= 4:
            return "Cant Lose Them"
        elif r <= 2 and f <= 2:
            return "Lost"
        else:
            return "Needs Attention"

    df["rfm_segment"] = df.apply(rfm_segment, axis=1)
    df.to_csv(EXPORT_DIR / "rfm_customers.csv", index=False)

    # Segment summary
    summary = df.groupby("rfm_segment").agg(
        customers=("customer_id", "count"),
        avg_recency=("recency_days", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_monetary=("monetary", "mean"),
        total_revenue=("monetary", "sum"),
    ).round(2).reset_index()
    summary["pct_customers"] = (summary["customers"] / summary["customers"].sum() * 100).round(1)
    summary["pct_revenue"] = (summary["total_revenue"] / summary["total_revenue"].sum() * 100).round(1)
    summary = summary.sort_values("total_revenue", ascending=False)
    summary.to_csv(EXPORT_DIR / "rfm_segments.csv", index=False)
    print(f"  Exported rfm_customers.csv ({len(df)} rows)")
    print(f"  Exported rfm_segments.csv ({len(summary)} rows)")


def export_products(conn):
    """07. Product analysis."""
    print("\n07. Product Analysis")

    df = pd.read_sql("""
        SELECT
            stock_code,
            description,
            COUNT(DISTINCT invoice) AS times_ordered,
            SUM(quantity) AS total_quantity,
            ROUND(SUM(revenue), 2) AS total_revenue,
            ROUND(AVG(price), 2) AS avg_price
        FROM transactions
        WHERE description IS NOT NULL
        GROUP BY stock_code, description
        ORDER BY total_revenue DESC
        LIMIT 30
    """, conn)
    df.to_csv(EXPORT_DIR / "top_products.csv", index=False)
    print(f"  Exported top_products.csv ({len(df)} rows)")

    # Basket analysis
    df = pd.read_sql("""
        SELECT
            STRFTIME('%Y-%m', invoice_date) AS month,
            COUNT(DISTINCT invoice) AS total_orders,
            ROUND(CAST(COUNT(*) AS REAL) / COUNT(DISTINCT invoice), 1) AS avg_items_per_order,
            ROUND(SUM(revenue) / COUNT(DISTINCT invoice), 2) AS avg_order_value
        FROM transactions
        GROUP BY STRFTIME('%Y-%m', invoice_date)
        ORDER BY month
    """, conn)
    df.to_csv(EXPORT_DIR / "basket_metrics.csv", index=False)
    print(f"  Exported basket_metrics.csv ({len(df)} rows)")


def main():
    print("=" * 60)
    print("E-commerce Customer Retention Analysis")
    print("=" * 60)

    # Set up database if needed
    if not DB_PATH.exists():
        setup_database()
    else:
        print(f"Using existing database: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)

    export_overview(conn)
    export_cohort(conn)
    export_retention(conn)
    export_churn(conn)
    export_clv(conn)
    export_rfm(conn)
    export_products(conn)

    conn.close()

    print("\n" + "=" * 60)
    csv_files = list(EXPORT_DIR.glob("*.csv"))
    print(f"Done! {len(csv_files)} CSV files exported to {EXPORT_DIR}/")
    print("Open these in Tableau Public to build your dashboard.")
    print("=" * 60)


if __name__ == "__main__":
    main()
