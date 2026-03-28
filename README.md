# E-commerce Customer Retention Analysis
**SQL-Driven Retention Intelligence for Online Retail**

*Emma Poh | Personal Project*

## Overview
A customer retention analysis of a UK-based online retailer using SQL and data visualisation. Starting from 525K+ transaction records, I built a complete analytical pipeline — from cohort analysis and churn detection to RFM segmentation and customer lifetime value estimation — producing actionable insights and a Tableau Public dashboard.

## Key Findings
- **65% of customers are one-time buyers** — yet repeat customers (35%) generate over 80% of total revenue
- **Month-over-month retention averages ~25%** — significant opportunity to reduce early-stage churn
- **Top 10% of customers by CLV contribute ~50% of revenue** — high-value segment worth dedicated retention efforts
- **RFM segmentation identifies 8 distinct customer groups** — from "Champions" driving consistent revenue to "At Risk" customers showing declining engagement
- **UK dominates at 83% of revenue** — but EIRE, Netherlands, and Germany show strong per-customer value

## Dataset
[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) from the UCI Machine Learning Repository — real transaction data from a UK-based online retailer (Dec 2009 – Dec 2010).

| Metric | Value |
|--------|-------|
| Raw rows | 525,461 |
| After cleaning | 407,664 |
| Unique customers | 4,312 |
| Countries | 40 |
| Total revenue | ~£8.8M |

## Project Structure
```
ecommerce-customer-retention/
├── queries/                          # PostgreSQL queries (portfolio syntax)
│   ├── 01_overview.sql               # Business metrics, monthly trends, revenue by country
│   ├── 02_cohort_analysis.sql        # Customer cohorts + retention by month offset
│   ├── 03_retention.sql              # Month-over-month retention, customer segments
│   ├── 04_churn.sql                  # Churn status, churn by cohort, revenue at risk
│   ├── 05_customer_lifetime_value.sql # CLV components, decile distribution, top 10% analysis
│   ├── 06_rfm_segmentation.sql       # RFM scoring (1-5), segment labels, segment summary
│   └── 07_product_analysis.sql       # Top products, repeat-customer products, basket metrics
├── exports/                          # 14 Tableau-ready CSV files
├── data/
│   └── online_retail_II.xlsx         # Source dataset (not included — download from UCI)
├── run_analysis.py                   # Python pipeline: Excel → SQLite → CSV exports
└── README.md
```

## Analysis Modules

### 01. Business Overview
High-level metrics, monthly revenue trends, and geographic revenue breakdown. Establishes the baseline for all subsequent analysis.

### 02. Cohort Analysis
Groups customers by first-purchase month and tracks return rates over 12 months. Uses `DATE_TRUNC`, `AGE`, and `EXTRACT` for month-offset calculations. Produces a retention heatmap showing how each cohort decays over time.

### 03. Retention Rates
Calculates month-over-month retention using self-joins with `INTERVAL '1 month'`. Segments customers by purchase frequency (one-time, 2–3 orders, 4–10, 10+) to quantify revenue concentration.

### 04. Churn Analysis
Classifies customers as Active (≤30 days), At Risk (31–90 days), or Churned (90+ days) based on recency. Analyses churn rates by cohort and quantifies revenue at risk from each segment.

### 05. Customer Lifetime Value
Estimates projected annual CLV using average order value × purchase frequency × 12 months. Breaks the customer base into revenue deciles using `NTILE(10)` to show value concentration.

### 06. RFM Segmentation
Scores every customer on Recency, Frequency, and Monetary value (1–5 scale via `NTILE`). Maps scores to 8 business-friendly segments: Champions, Loyal Customers, New Customers, Potential Loyalists, At Risk, Can't Lose Them, Lost, and Needs Attention.

### 07. Product Analysis
Identifies top-performing products, products most associated with repeat customers, and monthly basket size trends (average items per order, average order value).

## SQL Highlights
The `.sql` files use **PostgreSQL** syntax for portfolio presentation:
- `TO_CHAR()` and `DATE_TRUNC()` for date formatting
- `EXTRACT(YEAR/MONTH FROM AGE(...))` for date arithmetic
- `INTERVAL '1 month'` for retention self-joins
- `NTILE()` window function for decile/quintile scoring
- `::NUMERIC` casting for precise rounding
- CTEs (`WITH`) for readable multi-step logic

The Python pipeline (`run_analysis.py`) adapts this logic for local SQLite execution and exports results as Tableau-ready CSVs.

## Tableau Dashboard
The 14 exported CSV files are designed for a Tableau Public dashboard covering:
- Monthly revenue and customer trends
- Cohort retention heatmap
- Customer segment breakdown
- Churn status distribution
- CLV decile analysis
- RFM segment comparison
- Top product performance

## Setup
```bash
# 1. Download dataset from UCI ML Repository
#    https://archive.ics.uci.edu/dataset/502/online+retail+ii
#    Place online_retail_II.xlsx in data/

# 2. Run the analysis pipeline
pip install pandas openpyxl
python run_analysis.py

# 3. Open exports/ CSVs in Tableau Public to build your dashboard
```

## Tech Stack
PostgreSQL | Python 3.10+ | pandas | SQLite (local execution) | Tableau Public

## Author
**Emma Poh** — Personal Project
- Email: emmalynpoh@gmail.com
- LinkedIn: [linkedin.com/in/emmalynpoh](https://www.linkedin.com/in/emmalynpoh)
- Portfolio: [emmabiee.github.io](https://emmabiee.github.io)
