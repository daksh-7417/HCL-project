# Oracle load runbook

1. Generate `data/processed/sales_clean.csv` from the repository root:
   `python python/clean_sales.py`
2. Connect to a dedicated Oracle 12c-or-newer schema with SQL*Plus.
3. Run `@sql/schema.sql`.
4. From the repository root, load cleaned UTF-8 CSV data:
   `sqlldr userid=<user>/<password>@<service> control=sql/load_data.ctl log=reports/sqlldr.log bad=reports/sqlldr.bad`
5. Run `@sql/transform_dimensions.sql`, then `@sql/views_and_queries.sql`.
6. Compare the fact row count and `SUM(sales)` to
   `reports/data_quality_report.json`; the allowed absolute sales variance is
   at most 0.1%.

The SQL*Loader control file uses a relative input path; run the command from
the project root. Supply credentials interactively or through an Oracle wallet
in real deployments; do not commit credentials.
