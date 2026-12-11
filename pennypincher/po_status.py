"""Calculations for month-end purchase order status."""

from datetime import date, datetime

import pandas as pd


PO_COLUMNS = {
    "Snapshot_Date",
    "PO_Number",
    "PO_Amount_EUR",
    "Invoiced_To_Date_EUR",
    "Remaining_EUR",
    "Last_Invoice_Date",
}


def _check_columns(po_snapshots: pd.DataFrame) -> None:
    missing = sorted(PO_COLUMNS - set(po_snapshots.columns))
    if missing:
        raise ValueError(
            "The PO snapshot data is missing required columns: "
            f"{', '.join(missing)}. Load the data with the PennyPincher loader first."
        )


def get_po_status(
    po_snapshots: pd.DataFrame,
    snapshot_date: str | date | datetime | pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Return POs for one month-end snapshot, sorted by percent used.

    When no date is supplied, the latest snapshot is selected. ``Percent_Used``
    is percentage points (for example, 90.0 means 90%). A negative remaining
    balance is flagged as an overrun. A zero-value PO has no meaningful percent
    used, so its ``Percent_Used`` value is missing.
    """
    _check_columns(po_snapshots)
    snapshot_dates = pd.to_datetime(po_snapshots["Snapshot_Date"], errors="coerce")
    if snapshot_dates.isna().any():
        raise ValueError("The PO snapshots contain an invalid Snapshot_Date value.")

    if snapshot_date is None:
        selected_date = snapshot_dates.max()
    else:
        selected_date = pd.to_datetime(snapshot_date, errors="coerce")
        if pd.isna(selected_date):
            raise ValueError(f"Invalid PO snapshot date: {snapshot_date}.")

    selected = po_snapshots.loc[snapshot_dates.eq(selected_date)].copy()
    if selected.empty:
        raise ValueError(
            f"No PO snapshot is available for {selected_date.strftime('%Y-%m-%d')}."
        )
    if selected["PO_Number"].duplicated().any():
        raise ValueError("A PO appears more than once in the selected snapshot.")

    selected["Percent_Used"] = (
        selected["Invoiced_To_Date_EUR"] / selected["PO_Amount_EUR"] * 100
    ).where(selected["PO_Amount_EUR"] != 0)
    selected["Percent_Remaining"] = (
        selected["Remaining_EUR"] / selected["PO_Amount_EUR"] * 100
    ).where(selected["PO_Amount_EUR"] != 0)
    selected["Over_PO_Amount"] = selected["Remaining_EUR"] < 0

    return selected.sort_values(
        "Percent_Used", ascending=False, na_position="last", ignore_index=True
    )
