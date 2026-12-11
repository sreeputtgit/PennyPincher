"""Forecast versus actuals calculations."""

import pandas as pd


FORECAST_COLUMNS = {
    "Month",
    "Cost_Center",
    "Platform_L2",
    "Cost_Cluster",
    "Forecast_EUR",
}
ACTUALS_COLUMNS = {
    "Posting_Period",
    "Source_Cost_Center",
    "Cost_Cluster",
    "GL_Group",
    "Amount_EUR",
}
EXCLUDED_GL_GROUPS = {"Reclass", "Accrual"}
GROUP_COLUMNS = ["Month", "Cost_Center", "Platform_L2", "Cost_Cluster"]


def _check_columns(data: pd.DataFrame, required: set[str], table_name: str) -> None:
    missing = sorted(required - set(data.columns))
    if missing:
        raise ValueError(
            f"The {table_name} data is missing required columns: "
            f"{', '.join(missing)}. Load the data with the PennyPincher loader first."
        )


def calculate_variance(
    forecast: pd.DataFrame, actuals: pd.DataFrame
) -> pd.DataFrame:
    """Return monthly variance by cost center, platform, and cost cluster.

    Variance is signed actuals minus forecast. Actual GL groups ``Reclass`` and
    ``Accrual`` are excluded. A positive percentage means actuals were above
    forecast; a negative percentage means they were below. Percentages are
    stored as percentage points (for example, 10.0 means 10%).
    """
    _check_columns(forecast, FORECAST_COLUMNS, "Forecast")
    _check_columns(actuals, ACTUALS_COLUMNS, "Actuals")

    cost_center_platforms = forecast[["Cost_Center", "Platform_L2"]].drop_duplicates()
    if cost_center_platforms["Cost_Center"].duplicated().any():
        raise ValueError("A forecast cost center maps to more than one platform.")

    actuals_for_comparison = actuals.loc[
        ~actuals["GL_Group"].isin(EXCLUDED_GL_GROUPS)
    ].copy()
    actuals_for_comparison = actuals_for_comparison.rename(
        columns={"Posting_Period": "Month", "Source_Cost_Center": "Cost_Center"}
    )
    actuals_for_comparison = actuals_for_comparison.merge(
        cost_center_platforms,
        on="Cost_Center",
        how="left",
        validate="many_to_one",
    )
    unmapped_cost_centers = sorted(
        actuals_for_comparison.loc[
            actuals_for_comparison["Platform_L2"].isna(), "Cost_Center"
        ]
        .astype(str)
        .unique()
    )
    if unmapped_cost_centers:
        raise ValueError(
            "Actuals cost centers are missing from the forecast platform mapping: "
            f"{', '.join(unmapped_cost_centers)}."
        )

    forecast_totals = (
        forecast.groupby(GROUP_COLUMNS, as_index=False, dropna=False)["Forecast_EUR"]
        .sum()
    )
    actual_totals = (
        actuals_for_comparison.groupby(
            GROUP_COLUMNS, as_index=False, dropna=False
        )["Amount_EUR"]
        .sum()
        .rename(columns={"Amount_EUR": "Actual_EUR"})
    )

    variance = forecast_totals.merge(
        actual_totals, on=GROUP_COLUMNS, how="outer", validate="one_to_one"
    )
    variance["Forecast_EUR"] = variance["Forecast_EUR"].fillna(0.0)
    variance["Actual_EUR"] = variance["Actual_EUR"].fillna(0.0)
    variance["Variance_EUR"] = variance["Actual_EUR"] - variance["Forecast_EUR"]
    variance["Variance_Pct"] = (
        variance["Variance_EUR"] / variance["Forecast_EUR"] * 100
    ).where(variance["Forecast_EUR"] != 0)

    return variance[
        GROUP_COLUMNS
        + ["Forecast_EUR", "Actual_EUR", "Variance_EUR", "Variance_Pct"]
    ].sort_values(GROUP_COLUMNS, ignore_index=True)
