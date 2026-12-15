# Sales warehouse ER diagram

The fact table grain is one retained source transaction line (`source_row_id`).
`order_id` can repeat because an order can contain multiple products. Negative
profit is retained as a valid business outcome; negative sales are rejected by
the Python cleaning pipeline.

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "order date"
    DIM_DATE ||--o{ FACT_SALES : "ship date"
    DIM_CUSTOMER ||--o{ FACT_SALES : places
    DIM_PRODUCT ||--o{ FACT_SALES : contains
    DIM_GEOGRAPHY ||--o{ FACT_SALES : ships_to

    DIM_DATE {
        number date_key PK
        date calendar_date
        number calendar_year
        number quarter_number
        number month_number
        string year_month
    }
    DIM_CUSTOMER {
        number customer_key PK
        string customer_id UK
        string customer_name
        string segment
    }
    DIM_PRODUCT {
        number product_key PK
        string product_id UK
        string product_name
        string category
        string sub_category
    }
    DIM_GEOGRAPHY {
        number geography_key PK
        string country
        string region
        string state
        string city
        string postal_code
    }
    FACT_SALES {
        number source_row_id PK
        string order_id
        number order_date_key FK
        number ship_date_key FK
        number customer_key FK
        number product_key FK
        number geography_key FK
        number sales
        number quantity
        number discount
        number profit
    }
```
