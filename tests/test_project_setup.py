from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_sample_workbooks_are_available():
    """The app's default input workbooks should be present in the sample folder."""
    sample_folder = PROJECT_ROOT / "data" / "sample"

    assert (sample_folder / "Forecast_FY2026.xlsx").is_file()
    assert (sample_folder / "Actuals_FY2026.xlsx").is_file()
    assert (sample_folder / "PO_Report_FY2026.xlsx").is_file()
