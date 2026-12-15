let
    Source = Csv.Document(
        File.Contents("data/processed/sales_clean.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(
        Headers,
        {
            {"row_id", Int64.Type},
            {"order_id", type text},
            {"order_date", type date},
            {"ship_date", type date},
            {"ship_mode", type text},
            {"customer_id", type text},
            {"customer_name", type text},
            {"segment", type text},
            {"country", type text},
            {"city", type text},
            {"state", type text},
            {"postal_code", type text},
            {"region", type text},
            {"product_id", type text},
            {"category", type text},
            {"sub_category", type text},
            {"product_name", type text},
            {"sales", Currency.Type},
            {"quantity", Int64.Type},
            {"discount", Percentage.Type},
            {"profit", Currency.Type}
        },
        "en-US"
    ),
    FriendlyNames = Table.RenameColumns(
        Types,
        {
            {"row_id", "Source Row ID"},
            {"order_id", "Order ID"},
            {"order_date", "Order Date"},
            {"ship_date", "Ship Date"},
            {"ship_mode", "Ship Mode"},
            {"customer_id", "Customer ID"},
            {"customer_name", "Customer Name"},
            {"segment", "Segment"},
            {"country", "Country"},
            {"city", "City"},
            {"state", "State"},
            {"postal_code", "Postal Code"},
            {"region", "Region"},
            {"product_id", "Product ID"},
            {"category", "Category"},
            {"sub_category", "Sub-Category"},
            {"product_name", "Product Name"},
            {"sales", "Sales"},
            {"quantity", "Quantity"},
            {"discount", "Discount"},
            {"profit", "Profit"}
        }
    )
in
    FriendlyNames
