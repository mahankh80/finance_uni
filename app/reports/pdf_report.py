"""PDF finance report generation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.analytics_models import AnalyticsSnapshot


def _fmt(amount: float, currency: str = "Toman") -> str:
    return f"{int(amount):,} {currency}"


def write_finance_pdf(
    snapshot: AnalyticsSnapshot,
    output_path: str | Path,
    *,
    year: int | None = None,
    month: int | None = None,
    currency: str = "Toman",
) -> Path:
    """Write a summary finance report PDF and return the saved path."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    period = "All time"
    if year and month:
        period = f"{year}-{month:02d}"
    elif year:
        period = str(year)

    doc = SimpleDocTemplate(
        str(path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=18,
        spaceAfter=6,
        textColor=colors.HexColor("#1e3a5f"),
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#64748b"),
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=12,
        spaceBefore=10,
        spaceAfter=6,
        textColor=colors.HexColor("#334155"),
    )

    story: list = []
    story.append(Paragraph("Finance AI Manager — Financial Report", title_style))
    story.append(
        Paragraph(
            f"Generated: {datetime.now():%Y-%m-%d %H:%M} &nbsp;|&nbsp; Period: {period}",
            subtitle_style,
        )
    )

    kpi_rows = [
        ["Metric", "Value"],
        ["Income", _fmt(snapshot.monthly_income, currency)],
        ["Expense", _fmt(snapshot.monthly_expense, currency)],
        ["Balance", _fmt(snapshot.monthly_balance, currency)],
        ["Savings Rate", f"{snapshot.saving_rate_percent:.1f}%"],
        ["Budget Usage", f"{snapshot.budget_usage_percent:.1f}%"],
        ["Transactions", str(snapshot.transaction_count)],
        ["Avg Daily Expense", _fmt(snapshot.average_daily_expense, currency)],
    ]
    story.append(Paragraph("Summary KPIs", heading_style))
    story.append(_table(kpi_rows))
    story.append(Spacer(1, 0.4 * cm))

    if snapshot.expense_distribution:
        cat_rows = [["Category", "Amount", "Share"]]
        for row in snapshot.expense_distribution[:12]:
            cat_rows.append([
                row.category_name,
                _fmt(row.total_amount, currency),
                f"{row.percent_of_total:.1f}%",
            ])
        story.append(Paragraph("Expense Categories", heading_style))
        story.append(_table(cat_rows))
        story.append(Spacer(1, 0.4 * cm))

    if snapshot.budget_analysis:
        budget_rows = [["Category", "Budget", "Actual", "Usage"]]
        for row in snapshot.budget_analysis:
            budget_rows.append([
                row.category_name,
                _fmt(row.budget_limit, currency),
                _fmt(row.actual_expense, currency),
                f"{row.usage_percent:.0f}%",
            ])
        story.append(Paragraph("Budget vs Actual", heading_style))
        story.append(_table(budget_rows))
        story.append(Spacer(1, 0.4 * cm))

    if snapshot.cash_flow_series:
        flow_rows = [["Month", "Income", "Expense", "Balance"]]
        for row in snapshot.cash_flow_series[-12:]:
            flow_rows.append([
                row.month_label,
                _fmt(row.income, currency),
                _fmt(row.expense, currency),
                _fmt(row.balance, currency),
            ])
        story.append(Paragraph("Cash Flow Trend (last 12 months)", heading_style))
        story.append(_table(flow_rows))

    story.append(Spacer(1, 0.6 * cm))
    story.append(
        Paragraph(
            f"Highest expense: {snapshot.highest_expense_category} &nbsp;|&nbsp; "
            f"Highest income: {snapshot.highest_income_category}",
            subtitle_style,
        )
    )

    doc.build(story)
    return path


def _table(rows: list[list[str]]) -> Table:
    table = Table(rows, repeatRows=1)
    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ])
    )
    return table
