import pandas as pd
import pytest

from pennypincher.loaders import load_data
from pennypincher.po_status import get_po_status


def _snapshots(rows):
    return pd.DataFrame(
        rows,
        columns=[
            "Snapshot_Date",
            "PO_Number",
            "PO_Amount_EUR",
            "Invoiced_To_Date_EUR",
            "Remaining_EUR",
            "Last_Invoice_Date",
        ],
    )


def test_default_selects_latest_sample_snapshot_and_sorts_by_percent_used():
    data = load_data()

    result = get_po_status(data.po_snapshots)

    assert len(result) == 40
    assert result["Snapshot_Date"].eq("2026-12-31").all()
    assert result["Percent_Used"].is_monotonic_decreasing
    assert result["Over_PO_Amount"].equals(result["Remaining_EUR"].lt(0))
    assert result["Over_PO_Amount"].any()


def test_requested_snapshot_returns_only_that_month_end():
    result = get_po_status(load_data().po_snapshots, "2026-11-30")

    assert len(result) == 40
    assert result["Snapshot_Date"].eq("2026-11-30").all()


def test_percent_used_can_exceed_100_and_negative_remaining_is_flagged():
    snapshots = _snapshots(
        [("2026-11-30", 123, 100.0, 120.0, -20.0, "2026-11-15")]
    )

    result = get_po_status(snapshots).iloc[0]

    assert result["Percent_Used"] == 120.0
    assert result["Percent_Remaining"] == -20.0
    assert result["Over_PO_Amount"]
    assert result["Last_Invoice_Date"] == "2026-11-15"


def test_zero_amount_po_has_missing_percent_used():
    snapshots = _snapshots(
        [("2026-11-30", 123, 0.0, 0.0, 0.0, "")]
    )

    result = get_po_status(snapshots).iloc[0]

    assert pd.isna(result["Percent_Used"])
    assert pd.isna(result["Percent_Remaining"])
    assert not result["Over_PO_Amount"]


def test_missing_snapshot_date_has_a_clear_error():
    snapshots = _snapshots(
        [("2026-11-30", 123, 100.0, 20.0, 80.0, "2026-11-15")]
    )

    with pytest.raises(ValueError, match="No PO snapshot is available for 2026-10-31"):
        get_po_status(snapshots, "2026-10-31")


def test_missing_required_po_column_has_a_clear_error():
    snapshots = pd.DataFrame(columns=["Snapshot_Date", "PO_Number"])

    with pytest.raises(ValueError, match="missing required columns"):
        get_po_status(snapshots)
