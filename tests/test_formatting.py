import pytest

from pennypincher.formatting import format_eur_compact, variance_status


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (500, "€500"),
        (35_000, "€35K"),
        (938_000, "€938K"),
        (999_800, "€1M"),
        (1_000_000, "€1M"),
        (1_300_000, "€1.3M"),
        (12_400_000, "€12M"),
        (-35_000, "-€35K"),
        (float("nan"), "—"),
    ],
)
def test_format_eur_compact(amount, expected):
    assert format_eur_compact(amount) == expected


@pytest.mark.parametrize(
    ("percent", "threshold", "expected"),
    [
        (12, 10, "Above threshold"),
        (-12, 10, "Below threshold"),
        (10, 10, "Within threshold"),
        (0, 10, "Within threshold"),
        (None, 10, "No forecast"),
    ],
)
def test_variance_status(percent, threshold, expected):
    assert variance_status(percent, threshold) == expected
