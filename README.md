# PennyPincher

PennyPincher is a small Streamlit app for reviewing FY2026 FinOps forecast,
actuals, and purchase order status. It is a week-one course project, so the
focus is on a clear comparison and understandable calculations.

## Run the app

From the project folder, run:

```bash
uv run streamlit run app.py
```

The app starts with the sample files in `data/sample/`. To use different data,
open **Replace sample files** and upload all four inputs together.

## What the app shows

- **Variance:** YTD insights, a variance chart by cost cluster, and monthly
  detail for one or all months. Platform, month range, cost cluster, and
  variance threshold filters are available in the sticky filter panel.
- **Variance download:** The detailed variance table can be opened below the
  chart and downloaded as a CSV. The on-screen table rounds euros to whole
  amounts; the CSV keeps the source precision.
- **PO status:** Choose a month-end snapshot to review each PO's amount,
  invoiced-to-date, remaining amount and percent, percent used, last invoice
  date, and PO status. Negative remaining balances are marked as over the PO
  amount.

## Input files

| File | Contents |
|---|---|
| `data/sample/Forecast_FY2026.xlsx` | FY2026 forecast (`Forecast` sheet) |
| `data/sample/Actuals_FY2026.xlsx` | Finance actuals (`Actuals` sheet) |
| `data/sample/actuals_gl_accounts.csv` | GL account to GL group mapping |
| `data/sample/PO_Report_FY2026.xlsx` | Monthly PO snapshots (`PO_Snapshots` sheet) |

The sample files are read-only inputs. In the variance comparison, actual rows
with GL group `Reclass` or `Accrual` are excluded. Variance is actuals minus
forecast; see [the calculation guide](docs/calculations.md) for the exact
grouping, mappings, and percentage rules.

## Run the tests

```bash
uv run pytest
```

## Project notes

- [Week-one brief](docs/week1_brief.md)
- [Project plan and design iterations](docs/plan.md)
- [Architecture diagram](docs/architecture.md)
- [Calculation guide](docs/calculations.md)
- [Data dictionary](docs/DATA_DICTIONARY.md)

Screenshots and a demo video will be added as submission materials after the
app's visual review.
