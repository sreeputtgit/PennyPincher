import pandas as pd
import pytest

from pennypincher.loaders import load_data
from pennypincher.variance import calculate_variance


def _forecast(rows):
    return pd.DataFrame(
        rows,
        columns=["Month", "Cost_Center", "Platform_L2", "Cost_Cluster", "Forecast_EUR"],
    )


def _actuals(rows):
    return pd.DataFrame(
        rows,
        columns=[
            "Posting_Period",
            "Source_Cost_Center",
            "Cost_Cluster",
            "GL_Group",
            "Amount_EUR",
        ],
    )


def test_variance_groups_rows_excludes_reclasses_and_accruals():
    forecast = _forecast(
        [
            ("2026-01", "CC1", "Platform A", "Staff", 60.0),
            ("2026-01", "CC1", "Platform A", "Staff", 40.0),
            ("2026-01", "CC1", "Platform A", "Travel", 0.0),
        ]
    )
    actuals = _actuals(
        [
            ("2026-01", "CC1", "Staff", "Labour - Staff", 125.0),
            ("2026-01", "CC1", "Staff", "Reclass", -25.0),
            ("2026-01", "CC1", "Staff", "Accrual", 10.0),
            ("2026-01", "CC1", "Travel", "Travel", 15.0),
        ]
    )

    result = calculate_variance(forecast, actuals).set_index("Cost_Cluster")

    assert result.loc["Staff", "Forecast_EUR"] == 100.0
    assert result.loc["Staff", "Actual_EUR"] == 125.0
    assert result.loc["Staff", "Variance_EUR"] == 25.0
    assert result.loc["Staff", "Variance_Pct"] == 25.0
    assert result.loc["Travel", "Forecast_EUR"] == 0.0
    assert result.loc["Travel", "Actual_EUR"] == 15.0
    assert pd.isna(result.loc["Travel", "Variance_Pct"])


def test_variance_keeps_forecast_rows_without_actuals():
    forecast = _forecast(
        [("2026-01", "CC1", "Platform A", "Staff", 100.0)]
    )
    actuals = _actuals([])

    result = calculate_variance(forecast, actuals)

    assert len(result) == 1
    assert result.loc[0, "Actual_EUR"] == 0.0
    assert result.loc[0, "Variance_EUR"] == -100.0
    assert result.loc[0, "Variance_Pct"] == -100.0


def test_variance_rejects_actual_cost_centers_without_a_forecast_match():
    forecast = _forecast(
        [("2026-01", "CC1", "Platform A", "Staff", 100.0)]
    )
    actuals = _actuals(
        [("2026-01", "CC_UNKNOWN", "Staff", "Labour - Staff", 25.0)]
    )

    with pytest.raises(ValueError, match="missing from the forecast platform mapping"):
        calculate_variance(forecast, actuals)


def test_variance_rejects_cost_centers_assigned_to_multiple_platforms():
    forecast = _forecast(
        [
            ("2026-01", "CC1", "Platform A", "Staff", 100.0),
            ("2026-01", "CC1", "Platform B", "Staff", 20.0),
        ]
    )

    with pytest.raises(ValueError, match="maps to more than one platform"):
        calculate_variance(forecast, _actuals([]))


def test_actuals_minus_forecast_sign_and_percentage():
    forecast = _forecast(
        [("2026-01", "CC1", "Platform A", "Staff", 80.0)]
    )
    actuals = _actuals(
        [("2026-01", "CC1", "Staff", "Labour - Staff", 60.0)]
    )

    result = calculate_variance(forecast, actuals).iloc[0]

    assert result["Variance_EUR"] == -20.0
    assert result["Variance_Pct"] == -25.0


def test_sample_variances_reconcile_to_forecast_and_included_actual_totals():
    data = load_data()

    result = calculate_variance(data.forecast, data.actuals)
    included_actuals = data.actuals.loc[
        ~data.actuals["GL_Group"].isin({"Reclass", "Accrual"})
    ]

    assert result["Forecast_EUR"].sum() == pytest.approx(
        data.forecast["Forecast_EUR"].sum()
    )
    assert result["Actual_EUR"].sum() == pytest.approx(
        included_actuals["Amount_EUR"].sum()
    )
    assert result[["Platform_L2", "Cost_Center", "Cost_Cluster"]].notna().all().all()
