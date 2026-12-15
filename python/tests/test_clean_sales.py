import unittest

import pandas as pd

from python.clean_sales import clean_sales


def valid_row(row_id: int, **overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "Row ID": row_id,
        "Order ID": f"ORDER-{row_id}",
        "Order Date": "01/02/2017",
        "Ship Date": "01/04/2017",
        "Ship Mode": "Standard Class",
        "Customer ID": "C-1",
        "Customer Name": "Example Customer",
        "Segment": "Consumer",
        "Country": "United States",
        "City": "Seattle",
        "State": "Washington",
        "Postal Code": 98101,
        "Region": "West",
        "Product ID": "P-1",
        "Category": "Office Supplies",
        "Sub-Category": "Paper",
        "Product Name": "Notebook",
        "Sales": 12.5,
        "Quantity": 1,
        "Discount": 0.0,
        "Profit": 3.0,
    }
    row.update(overrides)
    return row


class CleanSalesTests(unittest.TestCase):
    def test_removes_duplicates_invalid_dates_negative_sales_and_bad_quantities(self) -> None:
        valid = valid_row(1)
        source = pd.DataFrame(
            [
                valid,
                valid.copy(),
                valid_row(2, **{"Order Date": "not-a-date"}),
                valid_row(3, **{"Sales": -5.0}),
                valid_row(4, **{"Quantity": 0}),
                valid_row(5, **{"Profit": -8.0}),
                valid_row(1, **{"Order ID": "CONFLICTING-ROW-ID"}),
                valid_row(6, **{"Customer ID": None}),
            ]
        )

        cleaned, rejected, report = clean_sales(source)

        self.assertEqual(len(cleaned), 2)
        self.assertEqual(len(rejected), 6)
        self.assertIn("duplicate full row", report["rejection_reasons"])
        self.assertIn("negative sales amount", report["rejection_reasons"])
        self.assertIn("duplicate source row ID", report["rejection_reasons"])
        self.assertIn("missing transaction or dimension key", report["rejection_reasons"])
        self.assertEqual(report["baseline_checks"]["invalid_or_missing_dates"], 1)
        self.assertEqual(report["baseline_checks"]["negative_profit_rows_preserved"], 1)
        self.assertTrue((cleaned["profit"] == -8.0).any())

    def test_fills_optional_dimensions_and_formats_dates_as_iso(self) -> None:
        source = pd.DataFrame(
            [
                valid_row(
                    1,
                    **{
                        "City": None,
                        "Order Date": "2/5/2017",
                        "Ship Date": "2/7/2017",
                    },
                )
            ]
        )

        cleaned, rejected, report = clean_sales(source)

        self.assertTrue(rejected.empty)
        self.assertEqual(cleaned.loc[0, "city"], "Unknown")
        self.assertEqual(cleaned.loc[0, "order_date"], "2017-02-05")
        self.assertEqual(report["optional_dimension_values_filled_as_unknown"]["city"], 1)

    def test_rejects_source_missing_required_columns(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            clean_sales(pd.DataFrame([{"Row ID": 1, "Sales": 2.0}]))


if __name__ == "__main__":
    unittest.main()
