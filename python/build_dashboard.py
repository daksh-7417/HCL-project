"""Build a self-contained, interactive HTML dashboard from cleaned sales data."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from clean_sales import DEFAULT_OUTPUT, PROJECT_ROOT


DEFAULT_DASHBOARD = PROJECT_ROOT / "powerbi" / "sales_dashboard.html"

PAGE_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sales Performance Dashboard</title>
<style>
:root{font-family:Inter,"Segoe UI",Arial,sans-serif;color:#18304b;background:#f4f7fb;font-synthesis:none}
*{box-sizing:border-box}body{margin:0;padding:28px;max-width:1480px;margin-inline:auto}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;margin-bottom:20px}
h1{font-size:28px;margin:0 0 5px}h2{font-size:16px;margin:0 0 14px}
.subtitle,.muted{color:#62748a;font-size:13px}.badge{background:#e2ebfb;color:#3157a4;padding:7px 11px;border-radius:20px;font-size:12px;font-weight:650}
.filters,.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:14px}
.filter,.card,.panel{background:#fff;border:1px solid #e3eaf2;border-radius:12px;box-shadow:0 2px 9px #1a365008}
.filter{padding:10px 12px}.filter label{display:block;color:#62748a;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;margin-bottom:6px}
select,button{font:inherit;color:#18304b}select{border:0;background:#fff;width:100%;font-size:14px;outline:none}
button{border:0;background:#edf3fc;color:#3157a4;padding:8px 11px;border-radius:8px;cursor:pointer;font-weight:600}
button:hover{background:#dae6f8}.kpis{grid-template-columns:repeat(6,minmax(0,1fr))}
.card{padding:15px}.card .label{font-size:12px;color:#62748a}.card .value{font-size:22px;font-weight:750;margin-top:8px;white-space:nowrap}
.charts{display:grid;grid-template-columns:1.55fr 1fr;gap:14px}.panel{padding:18px;min-width:0;margin-bottom:14px}.panel-head{display:flex;align-items:center;justify-content:space-between;gap:12px}
.panel svg{width:100%;height:auto;overflow:visible}.axis{fill:#73849a;font-size:10px}.gridline{stroke:#e8edf4;stroke-width:1}.series{fill:none;stroke:#3157a4;stroke-width:3}.dot{fill:#3157a4;stroke:white;stroke-width:2;cursor:pointer}
.bar{fill:#12a594;cursor:pointer}.bar:hover{fill:#0c8679}.regionbar{fill:#7b8fbd;cursor:pointer}.regionbar:hover{fill:#3157a4}
.subnote{font-size:12px;color:#718197;margin:8px 0 0}.drill{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.table-wrap{overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:10px 9px;border-bottom:1px solid #edf1f6}th{color:#62748a;font-size:11px;text-transform:uppercase;letter-spacing:.04em}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}.empty{padding:20px;text-align:center;color:#718197}
footer{font-size:12px;color:#718197;padding:3px 2px 16px}
@media(max-width:980px){.kpis{grid-template-columns:repeat(3,1fr)}.charts{grid-template-columns:1fr}}
@media(max-width:620px){body{padding:16px}.filters{grid-template-columns:repeat(2,1fr)}.kpis{grid-template-columns:repeat(2,1fr)}header{align-items:flex-start;flex-direction:column}.card .value{font-size:19px}}
</style>
</head>
<body>
<header>
 <div><h1>Sales Performance</h1><div class="subtitle">Retail transaction overview · order dates 2014–2017</div></div>
 <span class="badge">Source reconciled · 4 dimensions</span>
</header>
<section class="filters" aria-label="Dashboard slicers">
 <div class="filter"><label for="region">Region</label><select id="region"><option value="">All regions</option></select></div>
 <div class="filter"><label for="category">Category</label><select id="category"><option value="">All categories</option></select></div>
 <div class="filter"><label for="segment">Segment</label><select id="segment"><option value="">All segments</option></select></div>
 <div class="filter"><label for="period-grain">Trend detail</label><select id="period-grain"><option value="month">Month</option><option value="quarter">Quarter</option><option value="year">Year</option></select></div>
</section>
<section class="kpis" id="kpis" aria-label="Key performance indicators"></section>
<section class="charts">
 <article class="panel">
  <div class="panel-head"><div><h2>Sales trend</h2><div class="muted" id="trend-note">Select a point to drill into that period.</div></div>
   <div class="drill"><span class="muted" id="drill-status"></span><button id="clear-drill" type="button">Clear drill</button></div></div>
  <div id="trend-chart"></div>
 </article>
 <article class="panel"><h2>Sales by region</h2><div class="muted">Select a bar to apply the region slicer.</div><div id="region-chart"></div></article>
 <article class="panel"><h2>Top 10 products by sales</h2><div class="muted">Ranks products within the selected filters.</div><div id="product-chart"></div></article>
 <article class="panel"><h2>Sales by category</h2><div class="muted">Sales and profit context for each product category.</div><div id="category-chart"></div></article>
</section>
<article class="panel"><h2>Product detail</h2><div class="table-wrap" id="product-table"></div></article>
<footer>Source: supplied sales.csv. Negative sales, invalid dates, duplicate lines, and invalid quantities are excluded by the documented cleaning rules; negative profit is retained. Use the included Power BI files to author the native PBIX in Power BI Desktop.</footer>
<script id="sales-data" type="application/json">__DATA__</script>
<script>
"use strict";
const DATA = JSON.parse(document.getElementById("sales-data").textContent);
const COLORS = ["#3157a4", "#12a594", "#f2a541", "#d95d5d", "#8067b7", "#58a6c8"];
const money = value => new Intl.NumberFormat("en-US", {style:"currency",currency:"USD",maximumFractionDigits:0}).format(value);
const fullMoney = value => new Intl.NumberFormat("en-US", {style:"currency",currency:"USD",maximumFractionDigits:2}).format(value);
const number = value => new Intl.NumberFormat("en-US").format(value);
const esc = value => String(value ?? "");
const state = {region:"", category:"", segment:"", grain:"month", period:""};
const controls = ["region","category","segment"];
const byId = id => document.getElementById(id);
function addOptions(id, values) {
  const select = byId(id);
  for (const value of [...new Set(values)].filter(Boolean).sort()) {
    const option = document.createElement("option"); option.value = value; option.textContent = value; select.append(option);
  }
}
addOptions("region", DATA.map(row => row.region));
addOptions("category", DATA.map(row => row.category));
addOptions("segment", DATA.map(row => row.segment));
for (const id of controls) byId(id).addEventListener("change", () => { state[id] = byId(id).value; state.period = ""; render(); });
byId("period-grain").addEventListener("change", () => { state.grain = byId("period-grain").value; state.period = ""; render(); });
byId("clear-drill").addEventListener("click", () => { state.period = ""; render(); });
function periodKey(row) {
  const date = new Date(row.order_date + "T00:00:00");
  const year = date.getFullYear(), month = date.getMonth() + 1;
  if (state.grain === "year") return String(year);
  if (state.grain === "quarter") return year + "-Q" + (Math.floor((month - 1) / 3) + 1);
  return year + "-" + String(month).padStart(2, "0");
}
function rowsForFilters() {
  return DATA.filter(row => (!state.region || row.region === state.region)
    && (!state.category || row.category === state.category)
    && (!state.segment || row.segment === state.segment)
    && (!state.period || periodKey(row) === state.period));
}
function groupBy(rows, keyFn) {
  const groups = new Map();
  for (const row of rows) {
    const key = keyFn(row);
    if (!groups.has(key)) groups.set(key, {key, sales:0, profit:0, quantity:0, orders:new Set(), rows:0});
    const item = groups.get(key);
    item.sales += Number(row.sales); item.profit += Number(row.profit);
    item.quantity += Number(row.quantity); item.orders.add(row.order_id); item.rows++;
  }
  return [...groups.values()];
}
function metricCard(label, value) {
  const card = document.createElement("div"); card.className = "card";
  const title = document.createElement("div"); title.className = "label"; title.textContent = label;
  const result = document.createElement("div"); result.className = "value"; result.textContent = value;
  card.append(title, result); return card;
}
function renderKpis(rows) {
  const sales = rows.reduce((sum,row) => sum + Number(row.sales), 0);
  const profit = rows.reduce((sum,row) => sum + Number(row.profit), 0);
  const quantity = rows.reduce((sum,row) => sum + Number(row.quantity), 0);
  const orders = new Set(rows.map(row => row.order_id)).size;
  const values = [
    ["Total sales", fullMoney(sales)], ["Total profit", fullMoney(profit)],
    ["Orders", number(orders)], ["Units sold", number(quantity)],
    ["Average order value", fullMoney(orders ? sales / orders : 0)],
    ["Profit margin", (sales ? (100 * profit / sales) : 0).toFixed(1) + "%"]
  ];
  const host = byId("kpis"); host.replaceChildren(...values.map(([label,value]) => metricCard(label,value)));
}
function svgRoot(width,height) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox",`0 0 ${width} ${height}`); svg.setAttribute("role","img"); return svg;
}
function svgElement(name, attrs, text) {
  const item = document.createElementNS("http://www.w3.org/2000/svg",name);
  for (const [key,value] of Object.entries(attrs || {})) item.setAttribute(key,String(value));
  if (text !== undefined) item.textContent = text;
  return item;
}
function renderTrend(rows) {
  const items = groupBy(rows, periodKey).sort((a,b) => a.key.localeCompare(b.key));
  const host = byId("trend-chart"); host.replaceChildren();
  if (!items.length) { host.textContent = "No sales match these filters."; return; }
  const width=760, height=285, left=62, right=16, top=18, bottom=42;
  const chart=svgRoot(width,height), values=items.map(item => item.sales);
  const max=Math.max(...values,1), min=Math.min(...values,0);
  const x=i => left + (items.length < 2 ? 0 : i*(width-left-right)/(items.length-1));
  const y=value => top + (max===min ? 0 : (max-value)*(height-top-bottom)/(max-min));
  for (let tick=0; tick<=4; tick++) {
    const value=max*tick/4, yy=y(value);
    chart.append(svgElement("line",{x1:left,y1:yy,x2:width-right,y2:yy,class:"gridline"}));
    chart.append(svgElement("text",{x:left-8,y:yy+4,"text-anchor":"end",class:"axis"},money(value)));
  }
  const points=items.map((item,index)=>`${x(index)},${y(item.sales)}`).join(" ");
  chart.append(svgElement("polyline",{points,class:"series"}));
  items.forEach((item,index)=>{
    const dot=svgElement("circle",{cx:x(index),cy:y(item.sales),r:5,class:"dot",tabindex:0});
    dot.append(svgElement("title",{},`${item.key}: ${fullMoney(item.sales)} · ${number(item.orders.size)} orders`));
    const selectPeriod=()=>{state.period=state.period===item.key?"":item.key;render();};
    dot.addEventListener("click",selectPeriod);
    dot.addEventListener("keydown",event=>{if(event.key==="Enter"||event.key===" "){event.preventDefault();selectPeriod();}});
    chart.append(dot);
  });
  const labelIndexes=new Set([0,Math.floor((items.length-1)/3),Math.floor(2*(items.length-1)/3),items.length-1]);
  for (const index of labelIndexes) chart.append(svgElement("text",{x:x(index),y:height-10,"text-anchor":"middle",class:"axis"},items[index].key));
  host.append(chart);
  byId("drill-status").textContent=state.period?`Showing ${state.period}`:"";
  byId("trend-note").textContent=state.period?"Click the selected point again or clear drill to show all periods.":"Select a point to drill into that year, quarter, or month.";
}
function renderBars(hostId, items, options={}) {
  const host=byId(hostId); host.replaceChildren();
  if (!items.length) { host.textContent="No sales match these filters."; return; }
  const width=520, rowHeight=31, top=8, left=options.left||172, height=top+items.length*rowHeight+8;
  const svg=svgRoot(width,height), max=Math.max(...items.map(item=>item.sales),1), usable=width-left-75;
  items.forEach((item,index)=>{
    const yy=top+index*rowHeight, label=esc(options.label?options.label(item):item.key);
    svg.append(svgElement("text",{x:left-8,y:yy+16,"text-anchor":"end",class:"axis"},label.length>25?label.slice(0,22)+"…":label));
    const bar=svgElement("rect",{x:left,y:yy+3,width:Math.max(1,usable*item.sales/max),height:21,rx:4,class:options.className||"bar",tabindex:0});
    bar.append(svgElement("title",{},`${label}: ${fullMoney(item.sales)}`));
    if(options.onClick){const click=()=>options.onClick(item);bar.addEventListener("click",click);bar.addEventListener("keydown",e=>{if(e.key==="Enter"){click();}});}
    svg.append(bar);
    svg.append(svgElement("text",{x:left+usable+8,y:yy+18,class:"axis"},money(item.sales)));
  });
  host.append(svg);
}
function renderProducts(rows) {
  const products=groupBy(rows,row=>row.product_id);
  const lookup=new Map();
  for(const row of rows) if(!lookup.has(row.product_id)) lookup.set(row.product_id,row.product_name);
  products.forEach(item=>{item.name=lookup.get(item.key)||item.key;});
  products.sort((a,b)=>b.sales-a.sales||a.key.localeCompare(b.key));
  const top=products.slice(0,10);
  renderBars("product-chart",top,{left:208,label:item=>item.name});
  const host=byId("product-table"), table=document.createElement("table");
  const head=document.createElement("thead"), header=document.createElement("tr");
  for(const [name,numeric] of [["Rank",true],["Product ID",false],["Product Name",false],["Sales",true],["Profit",true]]) {
    const th=document.createElement("th"); th.textContent=name; if(numeric)th.className="num"; header.append(th);
  }
  head.append(header); table.append(head);
  const body=document.createElement("tbody");
  top.forEach((item,index)=>{
    const tr=document.createElement("tr");
    const vals=[index+1,item.key,item.name,fullMoney(item.sales),fullMoney(item.profit)];
    vals.forEach((value,i)=>{const td=document.createElement("td");td.textContent=String(value);if(i===0||i>2)td.className="num";tr.append(td);});
    body.append(tr);
  });
  if(!top.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="No products match these filters.";tr.append(td);body.append(tr);}
  table.append(body);host.replaceChildren(table);
}
function render() {
  const rows=rowsForFilters();
  renderKpis(rows);
  renderTrend(rows);
  const regions=groupBy(rows,row=>row.region).sort((a,b)=>b.sales-a.sales);
  renderBars("region-chart",regions,{left:95,className:"regionbar",onClick:item=>{state.region=state.region===item.key?"":item.key;byId("region").value=state.region;state.period="";render();}});
  const categories=groupBy(rows,row=>row.category).sort((a,b)=>b.sales-a.sales);
  renderBars("category-chart",categories,{left:132,label:item=>`${item.key} · ${money(item.profit)} profit`});
  renderProducts(rows);
}
render();
</script>
</body>
</html>
"""


def build_dashboard(input_path: Path = DEFAULT_OUTPUT, output_path: Path = DEFAULT_DASHBOARD) -> Path:
    frame = pd.read_csv(input_path, encoding="utf-8-sig")
    required = {
        "order_id",
        "order_date",
        "region",
        "segment",
        "category",
        "product_id",
        "product_name",
        "sales",
        "profit",
        "quantity",
    }
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Cleaned file is missing required columns: {', '.join(missing)}")
    records = frame[
        [
            "order_id",
            "order_date",
            "region",
            "segment",
            "category",
            "product_id",
            "product_name",
            "sales",
            "profit",
            "quantity",
        ]
    ].to_dict(orient="records")
    data = json.dumps(records, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(PAGE_TEMPLATE.replace("__DATA__", data), encoding="utf-8")
    return output_path


if __name__ == "__main__":
    print(build_dashboard())
