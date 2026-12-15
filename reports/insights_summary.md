# Sales performance insights

## Dataset baseline

The supplied extract contains 9,994 line items spanning order dates from
2014-01-03 through 2017-12-30. It has 5,009 distinct orders, 793 customers,
and 1,862 product IDs. The source CSV uses Windows-1252 encoding; the cleaning
pipeline writes normalized UTF-8 output.

## Findings

- Source sales total **$2,297,200.86** and total profit **$286,397.02**.
- The source includes **1,871 loss-making line items**. These are retained,
  because negative profit is meaningful; they are not treated as bad sales.
- Annual sales grow from **$484,247.50 (2014)** to **$733,215.26 (2017)**.
- The **West** region leads source sales at **$725,457.82**, followed by East
  at $678,781.24, Central at $501,239.89, and South at $391,721.91.
- The leading product by sales is **Canon imageCLASS 2200 Advanced Copier**
  (product `TEC-CO-10004722`) at **$61,599.82**.

## Interpretation and caveats

These are descriptive results from the supplied file, not forecasts or causal
claims. Re-run the pipeline and dashboard builder after replacing the source
CSV; metrics in this summary describe the provided baseline. No returns table,
cost breakdown, target, or calendar/fiscal definition was supplied, so none is
assumed.
