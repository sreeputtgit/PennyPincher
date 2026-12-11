import pandas as pd
import pytest

from pennypincher.loaders import (
    ACTUALS_COLUMNS,
    FORECAST_COLUMNS,
    HIRE_TYPE_TO_COST_CLUSTER,
    GL_ACCOUNT_COLUMNS,
    PO_COLUMNS,
    _add_forecast_cost_cluster,
    _add_gl_groups,
    _check_columns,
    load_data,
)


def test_sample_workbooks_load_with_expected_row_counts():
    data = load_data()

    assert len(data.forecast) == 1599
    assert len(data.actuals) == 1044
    assert len(data.gl_accounts) == 22
    assert len(data.po_snapshots) == 432
    assert data.forecast["Forecast_EUR"].sum() == pytest.approx(9_335_350.0)
    assert data.actuals["Amount_EUR"].sum() == pytest.approx(3_353_415.21)


def test_loaded_tables_have_the_columns_needed_by_the_app():
    data = load_data()

    assert FORECAST_COLUMNS <= set(data.forecast.columns)
    assert ACTUALS_COLUMNS <= set(data.actuals.columns)
    assert GL_ACCOUNT_COLUMNS <= set(data.gl_accounts.columns)
    assert PO_COLUMNS <= set(data.po_snapshots.columns)


def test_gl_group_join_covers_each_actuals_row_without_changing_row_count():
    data = load_data()
    expected_groups = data.actuals["GL_Account"].map(
        data.gl_accounts.set_index("GL_Account")["GL_Group"]
    )

    assert len(data.actuals) == 1044
    assert data.actuals["GL_Group"].notna().all()
    pd.testing.assert_series_equal(
        data.actuals["GL_Group"], expected_groups, check_names=False
    )


def test_gl_group_join_rejects_duplicate_mapping_accounts():
    actuals = pd.DataFrame({"GL_Account": [610100]})
    gl_accounts = pd.DataFrame(
        {"GL_Account": [610100, 610100], "GL_Group": ["Labour - Staff"] * 2}
    )

    with pytest.raises(ValueError, match="duplicate GL_Account values"):
        _add_gl_groups(actuals, gl_accounts)


def test_gl_group_join_rejects_unmapped_actuals_accounts():
    actuals = pd.DataFrame({"GL_Account": [610100, 999999]})
    gl_accounts = pd.DataFrame(
        {"GL_Account": [610100], "GL_Group": ["Labour - Staff"]}
    )

    with pytest.raises(ValueError, match="missing from the GL account mapping: 999999"):
        _add_gl_groups(actuals, gl_accounts)


def test_forecast_gets_cost_clusters_for_all_hire_types():
    data = load_data()
    expected_clusters = data.forecast["Hire_Type"].map(HIRE_TYPE_TO_COST_CLUSTER)

    assert data.forecast["Cost_Cluster"].notna().all()
    pd.testing.assert_series_equal(
        data.forecast["Cost_Cluster"], expected_clusters, check_names=False
    )


def test_forecast_mapping_rejects_unknown_hire_types():
    forecast = pd.DataFrame({"Hire_Type": ["Unmapped type"]})

    with pytest.raises(ValueError, match="do not have a Cost_Cluster mapping"):
        _add_forecast_cost_cluster(forecast)


def test_each_person_month_forecast_equals_monthly_full_cost():
    forecast = load_data().forecast
    person_month = forecast.groupby(["Person_ID", "Month"])
    forecast_total = person_month["Forecast_EUR"].sum().sort_index()
    full_cost = person_month["Monthly_Full_Cost_EUR"].first().sort_index()

    pd.testing.assert_series_equal(
        forecast_total, full_cost, check_names=False, check_dtype=False
    )


def test_missing_required_column_has_a_helpful_error():
    data = pd.DataFrame(columns=["Month", "Forecast_EUR"])

    with pytest.raises(ValueError, match="Forecast sheet is missing required columns"):
        _check_columns(data, FORECAST_COLUMNS, "Forecast")
