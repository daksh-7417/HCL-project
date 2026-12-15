-- Load or refresh dimensions from the staging table after SQL*Loader completes.

MERGE INTO dim_customer target
USING (
    SELECT customer_id, MAX(customer_name) customer_name, MAX(segment) segment
    FROM sales_stage
    GROUP BY customer_id
) source
ON (target.customer_id = source.customer_id)
WHEN NOT MATCHED THEN
    INSERT (customer_id, customer_name, segment)
    VALUES (source.customer_id, source.customer_name, source.segment);

MERGE INTO dim_product target
USING (
    SELECT product_id, MAX(product_name) product_name,
           MAX(category) category, MAX(sub_category) sub_category
    FROM sales_stage
    GROUP BY product_id
) source
ON (target.product_id = source.product_id)
WHEN NOT MATCHED THEN
    INSERT (product_id, product_name, category, sub_category)
    VALUES (source.product_id, source.product_name, source.category, source.sub_category);

MERGE INTO dim_geography target
USING (
    SELECT DISTINCT country, region, state, city, postal_code
    FROM sales_stage
) source
ON (
    target.country = source.country
    AND target.region = source.region
    AND target.state = source.state
    AND target.city = source.city
    AND (target.postal_code = source.postal_code
         OR (target.postal_code IS NULL AND source.postal_code IS NULL))
)
WHEN NOT MATCHED THEN
    INSERT (country, region, state, city, postal_code)
    VALUES (source.country, source.region, source.state, source.city, source.postal_code);

MERGE INTO dim_date target
USING (
    SELECT min_date + LEVEL - 1 calendar_date
    FROM (
        SELECT TRUNC(MIN(event_date)) min_date, TRUNC(MAX(event_date)) max_date
        FROM (
            SELECT order_date event_date FROM sales_stage
            UNION ALL
            SELECT ship_date event_date FROM sales_stage
        )
    )
    CONNECT BY LEVEL <= max_date - min_date + 1
) source
ON (target.calendar_date = source.calendar_date)
WHEN NOT MATCHED THEN
    INSERT (
        date_key, calendar_date, calendar_year, quarter_number,
        month_number, month_name, year_month, day_of_month
    )
    VALUES (
        TO_NUMBER(TO_CHAR(source.calendar_date, 'YYYYMMDD')),
        source.calendar_date,
        TO_NUMBER(TO_CHAR(source.calendar_date, 'YYYY')),
        TO_NUMBER(TO_CHAR(source.calendar_date, 'Q')),
        TO_NUMBER(TO_CHAR(source.calendar_date, 'MM')),
        TO_CHAR(source.calendar_date, 'FMMonth'),
        TO_CHAR(source.calendar_date, 'YYYY-MM'),
        TO_NUMBER(TO_CHAR(source.calendar_date, 'DD'))
    );

COMMIT;

-- Insert only unseen source rows so re-running the load does not double-count facts.
INSERT INTO fact_sales (
    source_row_id, order_id, order_date_key, ship_date_key,
    customer_key, product_key, geography_key, ship_mode,
    sales, quantity, discount, profit
)
SELECT
    stage.row_id,
    stage.order_id,
    order_dim.date_key,
    ship_dim.date_key,
    customer_dim.customer_key,
    product_dim.product_key,
    geography_dim.geography_key,
    stage.ship_mode,
    stage.sales,
    stage.quantity,
    stage.discount,
    stage.profit
FROM sales_stage stage
JOIN dim_date order_dim ON order_dim.calendar_date = stage.order_date
JOIN dim_date ship_dim ON ship_dim.calendar_date = stage.ship_date
JOIN dim_customer customer_dim ON customer_dim.customer_id = stage.customer_id
JOIN dim_product product_dim ON product_dim.product_id = stage.product_id
JOIN dim_geography geography_dim
  ON geography_dim.country = stage.country
 AND geography_dim.region = stage.region
 AND geography_dim.state = stage.state
 AND geography_dim.city = stage.city
 AND (geography_dim.postal_code = stage.postal_code
      OR (geography_dim.postal_code IS NULL AND stage.postal_code IS NULL))
WHERE NOT EXISTS (
    SELECT 1 FROM fact_sales existing WHERE existing.source_row_id = stage.row_id
);

COMMIT;
