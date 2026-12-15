-- Reusable Oracle reporting views and acceptance-check queries.

CREATE OR REPLACE VIEW vw_sales_monthly AS
SELECT
    date_dim.calendar_year,
    date_dim.quarter_number,
    date_dim.month_number,
    date_dim.year_month,
    SUM(fact.sales) total_sales,
    SUM(fact.profit) total_profit,
    SUM(fact.quantity) units_sold,
    COUNT(DISTINCT fact.order_id) order_count
FROM fact_sales fact
JOIN dim_date date_dim ON date_dim.date_key = fact.order_date_key
GROUP BY date_dim.calendar_year, date_dim.quarter_number,
         date_dim.month_number, date_dim.year_month;

CREATE OR REPLACE VIEW vw_sales_top_products AS
SELECT product_id, product_name, category, total_sales, sales_rank
FROM (
    SELECT
        product_dim.product_id,
        product_dim.product_name,
        product_dim.category,
        SUM(fact.sales) total_sales,
        ROW_NUMBER() OVER (
            ORDER BY SUM(fact.sales) DESC, product_dim.product_id
        ) sales_rank
    FROM fact_sales fact
    JOIN dim_product product_dim ON product_dim.product_key = fact.product_key
    GROUP BY product_dim.product_id, product_dim.product_name, product_dim.category
)
WHERE sales_rank <= 10;

CREATE OR REPLACE VIEW vw_sales_by_region AS
SELECT
    geography.region,
    SUM(fact.sales) total_sales,
    SUM(fact.profit) total_profit,
    COUNT(DISTINCT fact.order_id) order_count
FROM fact_sales fact
JOIN dim_geography geography ON geography.geography_key = fact.geography_key
GROUP BY geography.region;

-- KPI definitions: sales/profit are transaction sums; orders are distinct Order IDs.
SELECT
    SUM(sales) total_sales,
    SUM(profit) total_profit,
    SUM(quantity) units_sold,
    COUNT(DISTINCT order_id) order_count,
    SUM(sales) / NULLIF(COUNT(DISTINCT order_id), 0) average_order_value,
    100 * SUM(profit) / NULLIF(SUM(sales), 0) profit_margin_pct
FROM fact_sales;

-- Monthly trend, chronologically sorted.
SELECT year_month, total_sales, total_profit, order_count
FROM vw_sales_monthly
ORDER BY calendar_year, month_number;

-- Top 10 products by sales; ties are broken by product ID for reproducibility.
SELECT sales_rank, product_id, product_name, category, total_sales
FROM vw_sales_top_products
ORDER BY sales_rank;

-- Category, segment, and geographic comparisons.
SELECT product_dim.category, SUM(fact.sales) total_sales, SUM(fact.profit) total_profit
FROM fact_sales fact
JOIN dim_product product_dim ON product_dim.product_key = fact.product_key
GROUP BY product_dim.category
ORDER BY total_sales DESC;

SELECT customer_dim.segment, SUM(fact.sales) total_sales, COUNT(DISTINCT fact.order_id) order_count
FROM fact_sales fact
JOIN dim_customer customer_dim ON customer_dim.customer_key = fact.customer_key
GROUP BY customer_dim.segment
ORDER BY total_sales DESC;

SELECT region, total_sales, total_profit, order_count
FROM vw_sales_by_region
ORDER BY total_sales DESC;

-- Validation: row count and total sales must reconcile to cleaned CSV within 0.1%.
SELECT COUNT(*) fact_rows, SUM(sales) fact_sales_total
FROM fact_sales;

-- Validation: these counts must be zero after the Python cleaning step.
SELECT
    SUM(CASE WHEN sales < 0 THEN 1 ELSE 0 END) negative_sales_rows,
    SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END) invalid_quantity_rows
FROM fact_sales;
