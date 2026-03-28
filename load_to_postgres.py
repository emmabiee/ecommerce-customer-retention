import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

# ── Load and clean Excel data ──────────────────────────────
print("Loading Excel file...")
df = pd.read_excel("data/online_retail_II.xlsx", engine="openpyxl")

# Rename columns
df = df.rename(columns={
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country"
})

# Clean: remove cancellations, zero/negative quantities and prices, missing customers
df = df[~df["invoice"].astype(str).str.startswith("C")]
df = df[df["quantity"] > 0]
df = df[df["price"] > 0]
df = df.dropna(subset=["customer_id"])
df["customer_id"] = df["customer_id"].astype(int)
df["revenue"] = df["quantity"] * df["price"]

print(f"Cleaned data: {len(df):,} rows, {df['customer_id'].nunique():,} customers")

# ── Connect to PostgreSQL ──────────────────────────────────
conn = psycopg2.connect(dbname="ecommerce_retention", user="emma", host="localhost", port=5432)
conn.autocommit = True
cur = conn.cursor()

# ── Create tables ──────────────────────────────────────────
cur.execute("DROP TABLE IF EXISTS transactions CASCADE;")
cur.execute("DROP TABLE IF EXISTS customers CASCADE;")

cur.execute("""
    CREATE TABLE transactions (
        invoice TEXT,
        stock_code TEXT,
        description TEXT,
        quantity INTEGER,
        invoice_date TIMESTAMP,
        price NUMERIC(10,2),
        customer_id INTEGER,
        country TEXT,
        revenue NUMERIC(12,2)
    );
""")

print("Inserting transactions...")
cols = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country", "revenue"]
values = [tuple(row) for row in df[cols].values]

# Insert in batches of 5000
for i in range(0, len(values), 5000):
    batch = values[i:i+5000]
    execute_values(cur, """
        INSERT INTO transactions (invoice, stock_code, description, quantity, invoice_date, price, customer_id, country, revenue)
        VALUES %s
    """, batch)
    print(f"  Inserted {min(i+5000, len(values)):,} / {len(values):,}")

# ── Create customers summary table ────────────────────────
print("Creating customers summary table...")
cur.execute("""
    CREATE TABLE customers AS
    SELECT
        customer_id,
        COUNT(DISTINCT invoice) AS total_orders,
        SUM(revenue) AS total_revenue,
        MIN(invoice_date) AS first_purchase,
        MAX(invoice_date) AS last_purchase,
        COUNT(DISTINCT DATE_TRUNC('month', invoice_date)) AS active_months
    FROM transactions
    GROUP BY customer_id;
""")

# ── Verify ─────────────────────────────────────────────────
cur.execute("SELECT COUNT(*) FROM transactions;")
tx_count = cur.fetchone()[0]
cur.execute("SELECT COUNT(*) FROM customers;")
cust_count = cur.fetchone()[0]
cur.execute("SELECT ROUND(SUM(revenue)::NUMERIC, 2) FROM transactions;")
total_rev = cur.fetchone()[0]

print(f"\nDone! Database loaded:")
print(f"  Transactions: {tx_count:,}")
print(f"  Customers:    {cust_count:,}")
print(f"  Total revenue: £{total_rev:,}")

cur.close()
conn.close()
