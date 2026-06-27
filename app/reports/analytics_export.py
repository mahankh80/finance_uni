"""Excel export helpers for analytics."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


def write_analytics_workbook(
    frames: dict[str, pd.DataFrame],
    output_path: str,
    currency: str,
) -> None:
    """Write analytics DataFrames to a formatted Excel workbook."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        for sheet_name, frame in frames.items():
            safe_name = sheet_name[:31]
            frame.to_excel(writer, sheet_name=safe_name, index=False)
            worksheet = writer.sheets[safe_name]
            _format_worksheet(worksheet, frame, currency)


def _format_worksheet(worksheet, frame: pd.DataFrame, currency: str) -> None:
    """Apply header styling and column widths."""
    header_fill = PatternFill("solid", fgColor="1E3A5F")
    header_font = Font(color="FFFFFF", bold=True)

    for cell in worksheet[1]:
        cell.fill = header_fill
        cell.font = header_font

    currency_columns = {
        "Income", "Expense", "Balance", "Total", "Average", "Budget",
        "Actual", "Remaining", "Current", "Previous", "Change", "Value",
    }

    for index, column in enumerate(frame.columns, start=1):
        column_letter = get_column_letter(index)
        values = [str(column)] + [
            str(value) for value in frame[column].fillna("").astype(str).tolist()
        ]
        width = min(max(len(value) for value in values) + 2, 40)
        worksheet.column_dimensions[column_letter].width = width

        if column in currency_columns:
            for row in range(2, worksheet.max_row + 1):
                cell = worksheet[f"{column_letter}{row}"]
                if isinstance(cell.value, (int, float)):
                    cell.number_format = "#,##0"
