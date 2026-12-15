"""Clean the supplied retail sales extract and produce an auditable QA report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "sales.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "processed" / "sales_clean.csv"
DEFAULT_REPORT = PROJECT_ROOT / "reports" / "data_quality_report.json"
DEFAULT_REJECTED = PROJECT_ROOT / "data" / "processed" / "sales_rejected.csv"

COLUMN_NAMES = {
    "Row ID": "row_id",
    "Order ID": "order_id",
    "Order Date": "order_date",
    "Ship Date": "ship_date",
    "Ship Mode": "ship_mode",
    "Customer ID": "customer_id",
    "Customer Name": "customer_name",
    "Segment": "segment",
    "Country": "country",
    "City": "city",
    "State": "state",
    "Postal Code": "postal_code",
    "Region": "region",
    "Product ID": "product_id",
    "Category": "category",
    "Sub-Category": "sub_category",
    "Product Name": "product_name",
    "Sales": "sales",
    "Quantity": "quantity",
    "Discount": "discount",
    "Profit": "profit",
}

REQUIRED_COLUMNS = {
    "row_id",
    "order_id",
    "order_date",
    "ship_date",
    "customer_id",
    "product_id",
    "region",
    "sales",
    "quantity",
}
OPTIONAL_DIMENSIONS = (
    "ship_mode",
    "customer_name",
    "segment",
    "country",
    "city",
    "state",
    "category",
    "sub_category",
    "product_name",
)
DATE_COLUMNS = ("order_date", "ship_date")
NUMERIC_COLUMNS = ("row_id", "postal_code", "sales", "quantity", "discount", "profit")


def load_source(path: Path) -> pd.DataFrame:
    """Read the provided CSV, which is Windows-1252 encoded."""
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="cp1252")


def clean_sales(source: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Normalize fields, remove invalid transactions, and report every exclusion."""
    frame = source.rename(columns=COLUMN_NAMES).copy()
    missing_columns = sorted(REQUIRED_COLUMNS.difference(frame.columns))
    if missing_columns:
        raise ValueError(f"Source is missing required columns: {', '.join(missing_columns)}")

    frame.columns = [str(column).strip().lower().replace(" ", "_") for column in frame.columns]
    original_rows = len(frame)
    for column in frame.columns:
        if not (
            pd.api.types.is_object_dtype(frame[column].dtype)
            or pd.api.types.is_string_dtype(frame[column].dtype)
        ):
            continue
        frame[column] = frame[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )
        frame[column] = frame[column].replace("", pd.NA)

    missing_before = {
        str(column): int(count)
        for column, count in frame.isna().sum().items()
        if int(count) > 0
    }

    reject_reasons: dict[Any, list[str]] = {}

    def reject(mask: pd.Series, reason: str) -> None:
        for index in frame.index[mask.fillna(False)]:
            reject_reasons.setdefault(index, []).append(reason)

    duplicate_rows = frame.duplicated(keep="first")
    duplicate_row_ids = frame["row_id"].duplicated(keep="first")
    reject(duplicate_rows, "duplicate full row")
    reject(duplicate_row_ids, "duplicate source row ID")

    for column in DATE_COLUMNS:
        frame[column] = pd.to_datetime(frame[column], errors="coerce")
    invalid_dates = frame[list(DATE_COLUMNS)].isna().any(axis=1)
    reject(invalid_dates, "missing or invalid order/ship date")

    for column in NUMERIC_COLUMNS:
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    invalid_numeric = frame[["sales", "quantity"]].isna().any(axis=1)
    reject(invalid_numeric, "missing or invalid sales/quantity")

    negative_sales = frame["sales"].lt(0)
    reject(negative_sales, "negative sales amount")
    nonpositive_quantity = frame["quantity"].le(0)
    reject(nonpositive_quantity, "non-positive quantity")
    reversed_dates = frame["ship_date"].notna() & frame["order_date"].notna() & (
        frame["ship_date"] < frame["order_date"]
    )
    reject(reversed_dates, "ship date precedes order date")
    missing_keys = frame[["row_id", "order_id", "customer_id", "product_id", "region"]].isna().any(axis=1)
    reject(missing_keys, "missing transaction or dimension key")

    rejected_indexes = set(reject_reasons)
    rejected = frame.loc[frame.index.isin(rejected_indexes)].copy()
    if not rejected.empty:
        rejected["reject_reason"] = [
            "; ".join(reject_reasons[index]) for index in rejected.index
        ]

    cleaned = frame.loc[~frame.index.isin(rejected_indexes)].copy()
    filled_missing: dict[str, int] = {}
    for column in OPTIONAL_DIMENSIONS:
        if column in cleaned.columns:
            count = int(cleaned[column].isna().sum())
            if count:
                filled_missing[column] = count
                cleaned[column] = cleaned[column].fillna("Unknown")

    for column in DATE_COLUMNS:
        cleaned[column] = cleaned[column].dt.strftime("%Y-%m-%d")

    source_sales = pd.to_numeric(
        pd.Series(source.get("Sales", source.get("sales", []))), errors="coerce"
    ).sum()
    cleaned_sales = float(cleaned["sales"].sum())
    difference = float(cleaned_sales - source_sales)
    reconciliation_pct = (
        abs(difference) / abs(float(source_sales)) * 100 if source_sales else 0.0
    )
    reason_counts: dict[str, int] = {}
    for reasons in reject_reasons.values():
        for reason in reasons:
            reason_counts[reason] = reason_counts.get(reason, 0) + 1

    report: dict[str, Any] = {
        "source_file": "data/sales.csv",
        "source_rows": original_rows,
        "clean_rows": len(cleaned),
        "rejected_rows": len(rejected),
        "rejection_reasons": reason_counts,
        "missing_values_before_cleaning": missing_before,
        "optional_dimension_values_filled_as_unknown": filled_missing,
        "sales_reconciliation": {
            "source_sales": round(float(source_sales), 4),
            "clean_sales": round(cleaned_sales, 4),
            "difference": round(difference, 4),
            "absolute_difference_pct": round(reconciliation_pct, 6),
            "within_0_1_percent": reconciliation_pct <= 0.1,
        },
        "baseline_checks": {
            "duplicate_full_rows": int(duplicate_rows.sum()),
            "duplicate_source_row_ids": int(duplicate_row_ids.sum()),
            "invalid_or_missing_dates": int(invalid_dates.sum()),
            "negative_sales_rows": int(negative_sales.sum()),
            "negative_profit_rows_preserved": int(
                pd.to_numeric(frame.get("profit", pd.Series(dtype=float)), errors="coerce")
                .lt(0)
                .sum()
            ),
            "nonpositive_quantity_rows": int(nonpositive_quantity.sum()),
            "ship_before_order_rows": int(reversed_dates.sum()),
        },
        "status": "PASS" if not rejected_indexes and reconciliation_pct <= 0.1 else "REVIEW",
    }
    return cleaned.reset_index(drop=True), rejected.reset_index(drop=True), report


def run_pipeline(
    input_path: Path = DEFAULT_INPUT,
    output_path: Path = DEFAULT_OUTPUT,
    report_path: Path = DEFAULT_REPORT,
    rejected_path: Path = DEFAULT_REJECTED,
) -> dict[str, Any]:
    source = load_source(input_path)
    cleaned, rejected, report = clean_sales(source)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    rejected_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(output_path, index=False, encoding="utf-8-sig")
    rejected.to_csv(rejected_path, index=False, encoding="utf-8-sig")
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--rejected", type=Path, default=DEFAULT_REJECTED)
    args = parser.parse_args()
    report = run_pipeline(args.input, args.output, args.report, args.rejected)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
