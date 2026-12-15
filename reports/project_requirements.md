# Project brief and acceptance criteria

## Problem statement

Retail stakeholders need a consistent view of sales, profit, order volume,
product performance, and regional trends. This project cleans the provided
retail transaction CSV, reconciles the cleaned output, stages the data in an
Oracle star schema, and presents the same KPIs in an interactive dashboard.

## KPI definitions

| KPI | Definition |
|---|---|
| Total Sales | Sum of line-item `Sales`; negative amounts are excluded by cleaning. |
| Total Profit | Sum of line-item `Profit`; negative profit is retained. |
| Orders | Distinct `Order ID`, not transaction-row count. |
| Units Sold | Sum of `Quantity`. |
| Average Order Value | Total Sales divided by distinct orders. |
| Profit Margin | Total Profit divided by Total Sales. |
| Top Products | Product ranking by sum of Sales; ties break by Product ID. |
| Monthly Trend | Sales grouped by order year and month, sorted chronologically. |

## Acceptance criteria and evidence

| Requirement | Evidence / result |
|---|---|
| Null, duplicate, negative sales, and invalid date checks | `python/clean_sales.py`, automated tests, and `data_quality_report.json`. |
| Preserve negative profit | Cleaner and test explicitly retain loss-making transaction lines. |
| Top 10 product ranking | Oracle view and dashboard ranking both sort by sales, then product ID. |
| Monthly sales trend | Oracle view and dashboard group by order month. |
| Source-to-cleaned sales reconciliation within 0.1% | Report records source/clean totals and the absolute variance percentage. |
| Five KPIs and three slicers | Dashboard preview has six KPI cards and Region, Category, and Segment selectors. |
| Drill-down | Select year/quarter/month granularity and click a period to filter the product ranking. |
| Oracle model and SQL | `sql/` contains DDL, SQL*Loader control file, dimension/fact load, views, and checks. |
| Native Power BI PBIX | Not generated in this environment because Power BI Desktop is unavailable. Use the included Power Query, DAX, theme, and build guide to save the report as PBIX in Power BI Desktop. |

## Data provenance

The supplied `data/sales.csv` is the project input. It has 9,994 records and a
Superstore-like schema. The original source listing/licence was not supplied;
confirm the upstream Kaggle dataset attribution and licence before redistribution.
