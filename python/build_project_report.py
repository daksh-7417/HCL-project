"""Generate a PDF report of sales results and explain the delivered outputs."""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from clean_sales import DEFAULT_OUTPUT, PROJECT_ROOT


DEFAULT_PDF = PROJECT_ROOT / "reports" / "Sales_Performance_Project_Report.pdf"
REPOSITORY_URL = "https://github.com/daksh-7417/HCL-project"
STUDENT_NAME = "Daksh"
ROLL_NUMBER = "2500320100413"
NAVY = colors.HexColor("#18304B")
BLUE = colors.HexColor("#3157A4")
TEAL = colors.HexColor("#12A594")
PALE = colors.HexColor("#F1F5FA")
MUTED = colors.HexColor("#60738A")
LINE = colors.HexColor("#DFE7F0")


def register_fonts() -> tuple[str, str]:
    for regular, bold in (
        (Path("C:/Windows/Fonts/arial.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")),
        (Path("C:/Windows/Fonts/calibri.ttf"), Path("C:/Windows/Fonts/calibrib.ttf")),
    ):
        if regular.is_file() and bold.is_file():
            pdfmetrics.registerFont(TTFont("ProjectSans", str(regular)))
            pdfmetrics.registerFont(TTFont("ProjectSans-Bold", str(bold)))
            return "ProjectSans", "ProjectSans-Bold"
    return "Helvetica", "Helvetica-Bold"


def make_styles() -> dict[str, ParagraphStyle]:
    regular, bold = register_fonts()
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle", parent=base["Title"], fontName=bold, fontSize=24,
            leading=30, textColor=NAVY, spaceAfter=8,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle", fontName=bold, fontSize=28, leading=34,
            textColor=colors.white, spaceAfter=8,
        ),
        "section": ParagraphStyle(
            "SectionHeading", parent=base["Heading2"], fontName=bold,
            fontSize=15, leading=19, textColor=NAVY, spaceAfter=8,
        ),
        "subsection": ParagraphStyle(
            "SubHeading", parent=base["Heading3"], fontName=bold,
            fontSize=10.5, leading=14, textColor=BLUE, spaceBefore=5, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "ReportBody", parent=base["BodyText"], fontName=regular,
            fontSize=9, leading=13, textColor=NAVY, spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "ReportSmall", parent=base["BodyText"], fontName=regular,
            fontSize=7.6, leading=10, textColor=NAVY,
        ),
        "muted": ParagraphStyle(
            "ReportMuted", parent=base["BodyText"], fontName=regular,
            fontSize=8, leading=11, textColor=MUTED, spaceAfter=5,
        ),
        "cover_label": ParagraphStyle(
            "CoverLabel", fontName=regular, fontSize=9, leading=13,
            textColor=colors.HexColor("#AFC3DE"),
        ),
        "cover_value": ParagraphStyle(
            "CoverValue", fontName=bold, fontSize=13, leading=18,
            textColor=colors.white,
        ),
        "cover_link": ParagraphStyle(
            "CoverLink", fontName=bold, fontSize=10.5, leading=15,
            textColor=colors.white,
        ),
        "cover_subtitle": ParagraphStyle(
            "CoverSubtitle", fontName=regular, fontSize=11, leading=17,
            textColor=colors.HexColor("#D7E4F6"),
        ),
    }


def fmt_money(value: float) -> str:
    return f"${value:,.2f}"


def make_table(rows: list[list[object]], widths: list[float], styles: dict) -> Table:
    converted: list[list[object]] = []
    for row_index, row in enumerate(rows):
        if row_index == 0:
            converted.append(
                [
                    Paragraph(f"<font color='white'><b>{escape(str(value))}</b></font>", styles["small"])
                    for value in row
                ]
            )
        else:
            converted.append(
                [
                    value if isinstance(value, Paragraph)
                    else Paragraph(escape(str(value)), styles["small"])
                    for value in row
                ]
            )
    table = Table(converted, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLUE),
        ("GRID", (0, 0), (-1, -1), 0.35, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
    ]))
    return table


def draw_cover(canvas, doc) -> None:
    width, height = letter
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, width, height, stroke=0, fill=1)
    canvas.setFillColor(colors.HexColor("#244775"))
    canvas.rect(0, 0, width * 0.16, height, stroke=0, fill=1)
    canvas.setFillColor(TEAL)
    canvas.roundRect(width - 112, height - 108, 48, 5, 2, stroke=0, fill=1)
    canvas.setStrokeColor(colors.HexColor("#45617F"))
    canvas.line(64, 82, width - 58, 82)
    canvas.setFont(doc.bold_font, 8)
    canvas.setFillColor(colors.HexColor("#AFC3DE"))
    canvas.drawString(64, 58, "SALES ANALYTICS  |  PROJECT SUBMISSION")
    canvas.restoreState()


def draw_page(canvas, doc) -> None:
    width, height = letter
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.line(48, height - 36, width - 48, height - 36)
    canvas.setFont(doc.bold_font, 7.5)
    canvas.setFillColor(NAVY)
    canvas.drawString(48, height - 27, "SALES PERFORMANCE DASHBOARD")
    canvas.setFont(doc.regular_font, 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(width - 48, height - 27, "PROJECT OUTPUTS & ANALYSIS")
    canvas.line(48, 34, width - 48, 34)
    canvas.drawString(48, 21, "Daksh  |  2500320100413")
    canvas.drawRightString(width - 48, 21, f"Page {doc.page}")
    canvas.restoreState()


def build_charts(frame: pd.DataFrame, folder: Path) -> dict[str, Path]:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 11,
        "text.color": "#18304B", "axes.labelcolor": "#60738A",
        "axes.edgecolor": "#DFE7F0", "axes.spines.top": False,
        "axes.spines.right": False, "figure.facecolor": "white",
        "axes.facecolor": "white", "savefig.facecolor": "white",
    })
    outputs: dict[str, Path] = {}
    dated = frame.assign(order_date=pd.to_datetime(frame["order_date"]))

    monthly = dated.set_index("order_date").resample("MS")["sales"].sum()
    fig, ax = plt.subplots(figsize=(9.2, 3.2))
    ax.plot(monthly.index, monthly.values, color="#3157A4", linewidth=2)
    ax.fill_between(monthly.index, monthly.values, color="#3157A4", alpha=0.10)
    ax.set_title("Monthly sales by order date", loc="left", fontweight="bold", pad=12)
    ax.set_ylabel("Sales (USD)")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value / 1000:,.0f}k"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.grid(axis="y", color="#E8EDF4", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    outputs["monthly"] = folder / "monthly.png"
    fig.savefig(outputs["monthly"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    annual = dated.assign(year=dated["order_date"].dt.year).groupby("year")["sales"].sum()
    fig, ax = plt.subplots(figsize=(7.1, 2.7))
    bars = ax.bar(annual.index.astype(str), annual.values, color="#12A594", width=0.58)
    ax.set_title("Annual sales", loc="left", fontweight="bold", pad=12)
    ax.set_ylabel("Sales (USD)")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value / 1000:,.0f}k"))
    ax.grid(axis="y", color="#E8EDF4", linewidth=0.8)
    ax.set_axisbelow(True)
    for bar, value in zip(bars, annual.values):
        ax.annotate(f"${value / 1000:,.0f}k", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 4), textcoords="offset points", ha="center", fontsize=7)
    fig.tight_layout()
    outputs["annual"] = folder / "annual.png"
    fig.savefig(outputs["annual"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    regions = frame.groupby("region")["sales"].sum().sort_values()
    fig, ax = plt.subplots(figsize=(6.8, 2.8))
    bars = ax.barh(regions.index, regions.values, color="#7B8FBD")
    ax.set_title("Sales by region", loc="left", fontweight="bold", pad=12)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value / 1000:,.0f}k"))
    ax.grid(axis="x", color="#E8EDF4", linewidth=0.8)
    ax.set_axisbelow(True)
    for bar, value in zip(bars, regions.values):
        ax.annotate(f"${value / 1000:,.0f}k", (bar.get_width(), bar.get_y() + bar.get_height() / 2),
                    xytext=(4, 0), textcoords="offset points", va="center", fontsize=7)
    fig.tight_layout()
    outputs["regions"] = folder / "regions.png"
    fig.savefig(outputs["regions"], dpi=160, bbox_inches="tight")
    plt.close(fig)

    products = (
        frame.groupby(["product_id", "product_name"], as_index=False)["sales"]
        .sum().sort_values(["sales", "product_id"], ascending=[False, True])
        .head(10).sort_values("sales")
    )
    labels = [str(n) if len(str(n)) <= 43 else str(n)[:40] + "..." for n in products.product_name]
    fig, ax = plt.subplots(figsize=(9.2, 4.1))
    bars = ax.barh(labels, products.sales, color="#3157A4")
    ax.set_title("Top 10 products by sales", loc="left", fontweight="bold", pad=12)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value / 1000:,.0f}k"))
    ax.grid(axis="x", color="#E8EDF4", linewidth=0.8)
    ax.set_axisbelow(True)
    for bar, value in zip(bars, products.sales):
        ax.annotate(f"${value / 1000:,.1f}k", (bar.get_width(), bar.get_y() + bar.get_height() / 2),
                    xytext=(4, 0), textcoords="offset points", va="center", fontsize=7)
    fig.tight_layout()
    outputs["products"] = folder / "products.png"
    fig.savefig(outputs["products"], dpi=160, bbox_inches="tight")
    plt.close(fig)
    return outputs


class ProjectReportDoc(SimpleDocTemplate):
    regular_font = "Helvetica"
    bold_font = "Helvetica-Bold"


def build_report(
    cleaned_path: Path = DEFAULT_OUTPUT,
    quality_path: Path = PROJECT_ROOT / "reports" / "data_quality_report.json",
    output_path: Path = DEFAULT_PDF,
) -> Path:
    frame = pd.read_csv(cleaned_path, encoding="utf-8-sig")
    required = {
        "order_id", "order_date", "region", "category", "product_id",
        "product_name", "sales", "profit", "quantity",
    }
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Cleaned file is missing required columns: {', '.join(missing)}")
    if not quality_path.is_file():
        raise FileNotFoundError(f"Data-quality report not found: {quality_path}")
    quality = json.loads(quality_path.read_text(encoding="utf-8"))
    if "sales_reconciliation" not in quality:
        raise ValueError("Data-quality report is missing sales reconciliation results.")

    styles = make_styles()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = ProjectReportDoc(
        str(output_path), pagesize=letter, leftMargin=48, rightMargin=48,
        topMargin=50, bottomMargin=48,
        title="Sales Performance Dashboard - Project Report",
        author=STUDENT_NAME,
        subject="Sales results, data quality, and project output explanations",
    )
    doc.regular_font, doc.bold_font = register_fonts()

    sales = float(frame.sales.sum())
    profit = float(frame.profit.sum())
    order_count = int(frame.order_id.nunique())
    units = int(frame.quantity.sum())
    customer_count = int(frame.customer_id.nunique()) if "customer_id" in frame else 0
    product_count = int(frame.product_id.nunique())
    average_order = sales / order_count if order_count else 0
    margin = profit / sales * 100 if sales else 0
    negative_profit = int(frame.profit.lt(0).sum())
    dated = frame.assign(order_date=pd.to_datetime(frame.order_date))
    annual = dated.assign(year=dated.order_date.dt.year).groupby("year").sales.sum()
    top = (
        frame.groupby(["product_id", "product_name"], as_index=False)
        .agg(sales=("sales", "sum"), profit=("profit", "sum"))
        .sort_values(["sales", "product_id"], ascending=[False, True])
        .head(10)
    )
    regions = frame.groupby("region", as_index=False).agg(
        sales=("sales", "sum"), profit=("profit", "sum")
    ).sort_values("sales", ascending=False)
    reconcile = quality["sales_reconciliation"]
    checks = quality.get("baseline_checks", {})

    story: list[object] = [
        Spacer(1, 1.48 * inch),
        Paragraph("PROJECT REPORT", styles["cover_label"]),
        Spacer(1, 12),
        Paragraph("Sales Performance<br/>Dashboard", styles["cover_title"]),
        Spacer(1, 8),
        Paragraph(
            "Retail sales analysis, data-quality validation, and explanation of project outputs",
            styles["cover_subtitle"],
        ),
        Spacer(1, 0.54 * inch),
    ]
    cover = Table([
        [Paragraph("STUDENT", styles["cover_label"]), Paragraph("ROLL NUMBER", styles["cover_label"])],
        [Paragraph(STUDENT_NAME, styles["cover_value"]), Paragraph(ROLL_NUMBER, styles["cover_value"])],
        [Paragraph("GITHUB REPOSITORY", styles["cover_label"]), Paragraph("BRANCH", styles["cover_label"])],
        [
            Paragraph(
                f'<link href="{REPOSITORY_URL}" color="white">'
                "github.com/daksh-7417/HCL-project</link>",
                styles["cover_link"],
            ),
            Paragraph("main", styles["cover_value"]),
        ],
    ], colWidths=[3.78 * inch, 2.20 * inch])
    cover.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#24415F")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#3A5878")),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#3A5878")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("SPAN", (0, 3), (0, 3)),
    ]))
    story.extend([
        cover, Spacer(1, 0.3 * inch),
        Paragraph(
            "Prepared from the supplied retail dataset. This report summarizes the measured "
            "results, dashboard visuals, quality checks, and project handoff files.",
            styles["cover_subtitle"],
        ),
        PageBreak(),
    ])

    story.extend([
        Paragraph("1. Executive summary", styles["section"]),
        Paragraph(
            f"The project analyzes <b>{len(frame):,} transaction lines</b> covering "
            f"{int(dated.order_date.dt.year.min())}–{int(dated.order_date.dt.year.max())}. "
            f"It records <b>{fmt_money(sales)}</b> in sales and <b>{fmt_money(profit)}</b> "
            f"in profit across <b>{order_count:,} distinct orders</b>. Sales reconcile "
            "to the source with zero measured variance. Results are descriptive, not causal forecasts.",
            styles["body"],
        ),
        Paragraph("Headline KPIs", styles["subsection"]),
        make_table([
            ["Measure", "Result", "Definition"],
            ["Total Sales", fmt_money(sales), "Sum of line-item sales"],
            ["Total Profit", fmt_money(profit), "Line-item profit; losses retained"],
            ["Orders", f"{order_count:,}", "Distinct order IDs"],
            ["Units Sold", f"{units:,}", "Sum of item quantities"],
            ["Average Order Value", fmt_money(average_order), "Sales divided by distinct orders"],
            ["Profit Margin", f"{margin:.2f}%", "Profit divided by sales"],
        ], [1.50 * inch, 1.32 * inch, 4.36 * inch], styles),
        Spacer(1, 8),
        Paragraph(
            f"The extract covers {customer_count:,} customers and {product_count:,} products. "
            f"It includes {negative_profit:,} loss-making line items. Negative profit is a "
            "valid business outcome and is retained.",
            styles["body"],
        ),
        Paragraph("Objective", styles["subsection"]),
        Paragraph(
            "Provide a repeatable workflow from the supplied CSV through cleaned data and "
            "quality evidence to sales trends, product/region analysis, Oracle scripts, "
            "and an interactive dashboard preview.",
            styles["body"],
        ),
        PageBreak(),
    ])

    with tempfile.TemporaryDirectory(prefix="sales-report-") as temp:
        charts = build_charts(frame, Path(temp))
        story.extend([
            Paragraph("2. Sales trend and regional performance", styles["section"]),
            Paragraph(
                "Monthly sales are grouped by order month. The peaks and troughs show "
                "variation through the year; no sales targets or fiscal calendar were supplied.",
                styles["body"],
            ),
            Image(str(charts["monthly"]), width=6.9 * inch, height=2.40 * inch),
            Spacer(1, 5),
            Paragraph(
                f"Calendar-year sales increased from <b>{fmt_money(float(annual.iloc[0]))}</b> "
                f"in {int(annual.index[0])} to <b>{fmt_money(float(annual.iloc[-1]))}</b> "
                f"in {int(annual.index[-1])}.",
                styles["body"],
            ),
            Image(str(charts["annual"]), width=5.25 * inch, height=2.0 * inch),
            PageBreak(),
            Paragraph("3. Product performance", styles["section"]),
            Paragraph(
                "Products are ranked by summed sales. Product ID breaks ties consistently. "
                "This ranking measures sales volume, not product margin or investment return.",
                styles["body"],
            ),
            Image(str(charts["products"]), width=6.9 * inch, height=3.08 * inch),
        ])
        product_rows: list[list[object]] = [["Rank", "Product ID", "Product", "Sales"]]
        for rank, row in enumerate(top.head(5).itertuples(index=False), start=1):
            product_rows.append([rank, row.product_id, row.product_name, fmt_money(float(row.sales))])
        story.extend([
            make_table(product_rows, [0.48 * inch, 1.38 * inch, 4.04 * inch, 1.28 * inch], styles),
            Spacer(1, 5),
            Paragraph(
                f"Top product: <b>{escape(str(top.iloc[0].product_name))}</b> "
                f"({escape(str(top.iloc[0].product_id))}), with "
                f"{fmt_money(float(top.iloc[0].sales))} in sales.",
                styles["body"],
            ),
            PageBreak(),
            Paragraph("4. Regional results and data quality", styles["section"]),
            Paragraph(
                "The regional chart compares observed sales totals. West leads this extract; "
                "the results do not explain why regions differ.",
                styles["body"],
            ),
            Image(str(charts["regions"]), width=5.65 * inch, height=2.33 * inch),
        ])
        region_rows: list[list[object]] = [["Region", "Sales", "Profit"]]
        for row in regions.itertuples(index=False):
            region_rows.append([row.region, fmt_money(float(row.sales)), fmt_money(float(row.profit))])
        story.extend([
            make_table(region_rows, [2.4 * inch, 2.0 * inch, 2.0 * inch], styles),
            Spacer(1, 8),
            Paragraph("Cleaning and reconciliation results", styles["subsection"]),
            make_table([
                ["Check", "Result", "Explanation"],
                ["Source / clean rows", f"{quality.get('source_rows', 0):,} / {quality.get('clean_rows', 0):,}",
                 "All supplied source rows remain in the clean extract."],
                ["Duplicate rows / IDs",
                 f"{checks.get('duplicate_full_rows', 0):,} / {checks.get('duplicate_source_row_ids', 0):,}",
                 "No repeated full records or source row identifiers."],
                ["Invalid dates / ship before order",
                 f"{checks.get('invalid_or_missing_dates', 0):,} / {checks.get('ship_before_order_rows', 0):,}",
                 "Dates parse and shipment does not precede the order."],
                ["Negative sales / bad quantity",
                 f"{checks.get('negative_sales_rows', 0):,} / {checks.get('nonpositive_quantity_rows', 0):,}",
                 "No negative sales or non-positive quantities."],
                ["Negative-profit rows kept", f"{checks.get('negative_profit_rows_preserved', 0):,}",
                 "Loss-making line items remain valid data."],
                ["Sales reconciliation", f"{reconcile.get('absolute_difference_pct', 0):.4f}%",
                 f"Source {fmt_money(float(reconcile.get('source_sales', 0)))}; clean "
                 f"{fmt_money(float(reconcile.get('clean_sales', 0)))}. Limit: 0.1%."],
            ], [1.58 * inch, 1.43 * inch, 3.89 * inch], styles),
            Spacer(1, 6),
            Paragraph(
                f"Overall QA status: <b>{escape(str(quality.get('status', 'UNKNOWN')))}</b>. "
                "No rows were rejected for this source extract. Rejected rows from future "
                "inputs are written with reasons to sales_rejected.csv.",
                styles["muted"],
            ),
            PageBreak(),
        ])

        story.extend([
            Paragraph("5. Explanation of project outputs", styles["section"]),
            Paragraph(
                "The delivered files below make the analysis reproducible and explain "
                "how the data moves from source to dashboard and database handoff.",
                styles["body"],
            ),
            make_table([
                ["Output", "Contents and purpose"],
                ["data/sales.csv", "Original supplied extract; retained unchanged as the analysis source."],
                ["data/processed/sales_clean.csv", "Normalized UTF-8 data with standard headers and ISO dates; used by analysis, dashboard, and Oracle load."],
                ["data/processed/sales_rejected.csv", "Excluded rows plus reasons; header-only when the source has no rejected records."],
                ["reports/data_quality_report.json", "Machine-readable row checks, rejection counts, sales reconciliation, and PASS/REVIEW status."],
                ["powerbi/sales_dashboard.html", "Interactive browser preview with six KPIs, three slicers, trend and drill-down, regional/category charts, and Top 10 products."],
                ["python/sales_analysis.ipynb", "Runnable notebook for QA, KPI calculations, monthly trend, top products, and regional results."],
                ["python/clean_sales.py + tests", "Reusable cleaning pipeline and tests for invalid records, duplicate IDs, missing dimensions, and retained losses."],
                ["sql/schema.sql + sql/ERD.md", "Oracle star-schema tables and a diagram of the fact-table grain and dimension relationships."],
                ["sql/load_data.ctl + sql/transform_dimensions.sql", "SQL*Loader mapping and dimension/fact loading, including duplicate-safe fact insertion."],
                ["sql/views_and_queries.sql", "Oracle KPI queries, monthly/region views, Top 10 ranking, and validity/reconciliation checks."],
                ["Power BI M + DAX + theme", "Power Query setup, reusable KPI formulas, visual theme, and instructions for authoring a native Power BI report."],
                ["README.md + reports/*.md", "Project requirements, metric definitions, insights, Oracle runbook, limitations, and setup instructions."],
            ], [2.25 * inch, 4.65 * inch], styles),
            Spacer(1, 8),
            Paragraph("Limitations and reproduction", styles["subsection"]),
            Paragraph(
                "<b>Power BI:</b> the HTML dashboard is a working preview, not a native PBIX. "
                "Power BI Desktop is needed to author/save the native report; the M query, "
                "DAX measures, theme, and build guide are included.<br/>"
                "<b>Oracle:</b> the SQL targets Oracle 12c or newer but was not run against "
                "an Oracle instance here. Use reports/oracle_runbook.md for loading.<br/>"
                "<b>Reproduce:</b> install requirements.txt, then run "
                "<font name='Courier'>python python\\clean_sales.py</font>, "
                "<font name='Courier'>python python\\build_dashboard.py</font>, and "
                "<font name='Courier'>python python\\build_project_report.py</font>. "
                "Run tests with "
                "<font name='Courier'>python -m unittest discover -s python\\tests -v</font>.",
                styles["body"],
            ),
            Paragraph(
                f"Repository: <link href='{REPOSITORY_URL}' color='#3157A4'>{REPOSITORY_URL}</link> (main branch).",
                styles["muted"],
            ),
        ])
        doc.build(story, onFirstPage=draw_cover, onLaterPages=draw_page)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cleaned", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--quality", type=Path,
        default=PROJECT_ROOT / "reports" / "data_quality_report.json",
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_PDF)
    args = parser.parse_args()
    result = build_report(args.cleaned, args.quality, args.output)
    print(f"Generated: {result}")
    print(f"Size: {result.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
