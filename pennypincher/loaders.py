"""Read and validate PennyPincher's forecast, actuals, and PO workbooks."""

from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import pandas as pd


SAMPLE_FOLDER = Path(__file__).resolve().parents[1] / "data" / "sample"

FORECAST_COLUMNS = {
    "Month",
    "Platform_L2",
    "Cost_Center",
    "Hire_Type",
    "PO_Number",
    "Person_ID",
    "Monthly_Full_Cost_EUR",
    "Forecast_EUR",
}
ACTUALS_COLUMNS = {
    "Posting_Period",
    "Source_Cost_Center",
    "GL_Account",
    "Cost_Cluster",
    "Doc_Type",
    "PO_Number",
    "Creditor",
    "Amount_EUR",
}
GL_ACCOUNT_COLUMNS = {"GL_Account", "GL_Group"}
PO_COLUMNS = {
    "Snapshot_Date",
    "PO_Number",
    "PO_Amount_EUR",
    "Invoiced_To_Date_EUR",
    "Remaining_EUR",
    "Last_Invoice_Date",
    "PO_Status",
    "Platform",
    "Cost_Center",
}

HIRE_TYPE_TO_COST_CLUSTER = {
    "Employee": "Staff",
    "Contingent Worker": "Contingent Workforce",
    "External Engagement": "External Engagements",
    "License": "Licenses",
    "Travel": "Travel",
    "Misc": "Miscellaneous",
}


@dataclass(frozen=True)
class FinOpsData:
    """The four tables needed to compare forecast, actuals, and POs."""

    forecast: pd.DataFrame
    actuals: pd.DataFrame
    gl_accounts: pd.DataFrame
    po_snapshots: pd.DataFrame


def _check_columns(
    data: pd.DataFrame, required_columns: set[str], table_name: str
) -> None:
    missing = sorted(required_columns - set(data.columns))
    if missing:
        raise ValueError(
            f"The {table_name} sheet is missing required columns: "
            f"{', '.join(missing)}. Check that you selected the correct file."
        )


def _add_gl_groups(actuals: pd.DataFrame, gl_accounts: pd.DataFrame) -> pd.DataFrame:
    """Add one GL group to each actuals row without changing the row count."""
    if gl_accounts["GL_Account"].duplicated().any():
        duplicates = sorted(
            gl_accounts.loc[
                gl_accounts["GL_Account"].duplicated(keep=False), "GL_Account"
            ].astype(str).unique()
        )
        raise ValueError(
            "The GL account mapping has duplicate GL_Account values: "
            f"{', '.join(duplicates)}. Each account must have one mapping."
        )

    original_row_count = len(actuals)
    grouped_actuals = actuals.merge(
        gl_accounts[["GL_Account", "GL_Group"]],
        on="GL_Account",
        how="left",
        validate="many_to_one",
    )
    if grouped_actuals["GL_Group"].isna().any():
        unmapped_accounts = sorted(
            grouped_actuals.loc[grouped_actuals["GL_Group"].isna(), "GL_Account"]
            .astype(str)
            .unique()
        )
        raise ValueError(
            "Some actuals GL accounts are missing from the GL account mapping: "
            f"{', '.join(unmapped_accounts)}."
        )
    if len(grouped_actuals) != original_row_count:
        raise ValueError("Joining the GL account mapping changed the actuals row count.")
    return grouped_actuals


def _add_forecast_cost_cluster(forecast: pd.DataFrame) -> pd.DataFrame:
    """Add the matching actuals Cost_Cluster for each forecast Hire_Type."""
    clustered_forecast = forecast.copy()
    clustered_forecast["Cost_Cluster"] = clustered_forecast["Hire_Type"].map(
        HIRE_TYPE_TO_COST_CLUSTER
    )
    if clustered_forecast["Cost_Cluster"].isna().any():
        unknown_types = sorted(
            clustered_forecast.loc[
                clustered_forecast["Cost_Cluster"].isna(), "Hire_Type"
            ]
            .astype(str)
            .unique()
        )
        raise ValueError(
            "Some forecast Hire_Type values do not have a Cost_Cluster mapping: "
            f"{', '.join(unknown_types)}."
        )
    return clustered_forecast


def load_data(
    forecast_file: str | Path | BinaryIO | None = None,
    actuals_file: str | Path | BinaryIO | None = None,
    gl_accounts_file: str | Path | BinaryIO | None = None,
    po_file: str | Path | BinaryIO | None = None,
) -> FinOpsData:
    """Load and connect the four inputs, using bundled samples by default.

    File-like inputs are supported so Streamlit uploads can use the same loader.
    The forecast gets an actuals-compatible ``Cost_Cluster`` column. Actuals
    get ``GL_Group`` from the separate GL account mapping CSV. Existing values
    and row counts are preserved by these additions.
    """
    forecast_source = forecast_file or SAMPLE_FOLDER / "Forecast_FY2026.xlsx"
    actuals_source = actuals_file or SAMPLE_FOLDER / "Actuals_FY2026.xlsx"
    gl_accounts_source = gl_accounts_file or SAMPLE_FOLDER / "actuals_gl_accounts.csv"
    po_source = po_file or SAMPLE_FOLDER / "PO_Report_FY2026.xlsx"

    forecast = pd.read_excel(
        forecast_source, sheet_name="Forecast", engine="openpyxl"
    )
    actuals = pd.read_excel(
        actuals_source, sheet_name="Actuals", engine="openpyxl"
    )
    gl_accounts = pd.read_csv(gl_accounts_source)
    po_snapshots = pd.read_excel(
        po_source, sheet_name="PO_Snapshots", engine="openpyxl"
    )

    _check_columns(forecast, FORECAST_COLUMNS, "Forecast")
    _check_columns(actuals, ACTUALS_COLUMNS, "Actuals")
    _check_columns(gl_accounts, GL_ACCOUNT_COLUMNS, "GL account mapping")
    _check_columns(po_snapshots, PO_COLUMNS, "PO_Snapshots")

    actuals = _add_gl_groups(actuals, gl_accounts)
    forecast = _add_forecast_cost_cluster(forecast)

    return FinOpsData(
        forecast=forecast,
        actuals=actuals,
        gl_accounts=gl_accounts,
        po_snapshots=po_snapshots,
    )
