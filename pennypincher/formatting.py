"""Small display helpers for amounts shown in the app."""

import math


def format_eur_compact(amount: float) -> str:
    """Format euros as whole euros, rounded thousands, or compact millions."""
    if not math.isfinite(amount):
        return "—"

    absolute_amount = abs(amount)
    sign = "-" if amount < 0 else ""

    if absolute_amount >= 1_000_000:
        millions = absolute_amount / 1_000_000
        if millions >= 10:
            value = f"{round(millions):,.0f}"
        else:
            value = f"{millions:.1f}".rstrip("0").rstrip(".")
        return f"{sign}€{value}M"

    if absolute_amount >= 1_000:
        thousands = round(absolute_amount / 1_000)
        if thousands >= 1_000:
            return f"{sign}€1M"
        return f"{sign}€{thousands:,}K"

    rounded_euros = round(absolute_amount)
    if rounded_euros >= 1_000:
        return f"{sign}€1K"
    return f"{sign}€{rounded_euros:,}"


def variance_status(percent: float | None, threshold: float) -> str:
    """Describe whether a variance percent is beyond the selected threshold."""
    if percent is None or not math.isfinite(float(percent)):
        return "No forecast"
    if percent > threshold:
        return "Above threshold"
    if percent < -threshold:
        return "Below threshold"
    return "Within threshold"
