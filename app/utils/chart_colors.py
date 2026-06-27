"""Category color mapping for charts and API responses."""

from __future__ import annotations

_CATEGORY_CHART_COLORS: dict[str, str] = {
    "food": "#EF4444",
    "transport": "#3B82F6",
    "entertainment": "#8B5CF6",
    "shopping": "#F97316",
    "other": "#64748B",
    "others": "#64748B",
    "uncategorized": "#64748B",
}

_FALLBACK_CATEGORY_COLOR = "#64748B"


def category_chart_color(category_name: str) -> str:
    """Return a stable chart color for a known expense category name."""
    normalized = category_name.strip().lower()
    if normalized in _CATEGORY_CHART_COLORS:
        return _CATEGORY_CHART_COLORS[normalized]
    for key, color in _CATEGORY_CHART_COLORS.items():
        if key in normalized:
            return color
    return _FALLBACK_CATEGORY_COLOR
