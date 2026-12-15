OPTIONS (SKIP=1, ERRORS=100)
LOAD DATA
CHARACTERSET AL32UTF8
INFILE 'data/processed/sales_clean.csv'
APPEND
INTO TABLE sales_stage
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    row_id          INTEGER EXTERNAL,
    order_id        CHAR(20),
    order_date      DATE "YYYY-MM-DD",
    ship_date       DATE "YYYY-MM-DD",
    ship_mode       CHAR(30),
    customer_id     CHAR(20),
    customer_name   CHAR(100),
    segment         CHAR(30),
    country         CHAR(60),
    city            CHAR(100),
    state           CHAR(100),
    postal_code     CHAR(20),
    region          CHAR(30),
    product_id      CHAR(30),
    category        CHAR(40),
    sub_category    CHAR(50),
    product_name    CHAR(250),
    sales           DECIMAL EXTERNAL,
    quantity        INTEGER EXTERNAL,
    discount        DECIMAL EXTERNAL,
    profit          DECIMAL EXTERNAL
)
