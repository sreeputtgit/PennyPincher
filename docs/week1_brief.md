# Week 1 brief: forecast, actuals, and PO comparison

## Goal

Build a small Streamlit app for a FinOps month-end task: load the FY2026
forecast, actuals, and purchase order (PO) report, then make it easier to see
where forecast and actual spending do not line up and what the PO position is.

The app is deliberately limited to this first comparison step. It should be
small, clear, and working by the course deadline of December 13. The person
building it is learning to code, so explain implementation choices in plain
language and keep each step small enough to follow.

See [the project plan and design iterations](plan.md),
[the architecture diagram](architecture.md), and
[the calculation rules](calculations.md) for the build history and current
implementation details.

## Week 1 boundaries

- Use Python, `uv`, Streamlit, pandas, OpenPyXL, Plotly, and pytest as the
  project develops. Ask before adding a library.
- Keep calculations and data handling in `pennypincher/`; keep the Streamlit
  screen in the top-level `app.py`.
- Add tests for calculation and loading logic as we build, and run
  `uv run pytest` before calling an implementation step complete.
- Do not build features planned for later course weeks, such as agents, chat,
  RAG, vector stores, MCP, evaluations, or automated owner nudges.
- Do not edit files in `data/sample/`.
- Ask before deleting files or pushing to GitHub.

## Input data

The sample data is in `data/sample/` and covers January through December 2026.
The four inputs are `Forecast_FY2026.xlsx`, `Actuals_FY2026.xlsx`,
`actuals_gl_accounts.csv`, and `PO_Report_FY2026.xlsx`. They are mock data and
should be treated as read-only inputs.

### Forecast: `Forecast_FY2026.xlsx`

The `Forecast` sheet has one row per person or item, squad, work bucket, and
month. Initial fields of interest are:

- `Month`
- `Platform_L2`
- `Cost_Center`
- `Hire_Type` (the forecast category, such as Employee or License)
- `PO_Number`
- `Forecast_EUR`

Other forecast fields may be needed to explain or filter a variance. The
workbook also contains project and organization reference sheets.

### Actuals: `Actuals_FY2026.xlsx`

The `Actuals` sheet has one row per finance-system line item. Initial fields of
interest are:

- `Posting_Period`
- `Source_Cost_Center`
- `GL_Account`
- `Cost_Cluster`
- `Doc_Type`
- `PO_Number`
- `Creditor`
- `Amount_EUR`

The separate `actuals_gl_accounts.csv` maps GL accounts to groups. The loader
joins `GL_Group` onto actuals by `GL_Account`. Week one excludes actual lines
whose GL group is `Reclass` or `Accrual` from the variance comparison.

### PO report: `PO_Report_FY2026.xlsx`

The `PO_Snapshots` sheet contains one row per PO per month-end snapshot. It
includes PO amounts, invoiced-to-date and remaining amounts, dates, status,
description, vendor, owner, requester, and approver. Use it to show basic PO
position in week one. Email addresses and automated nudges are later-course
work and are not part of this app yet.

## Week-one user experience

The Streamlit app has two tabs: **Variance** and **PO status**. A sticky filter
panel on the main page shows platform and cost-cluster multi-select pills, a
month range, a variance threshold, and a YTD/monthly view control. Optional
uploads are tucked into a collapsed “Replace sample files” section; all four
replacement files are required together.

The Variance tab starts with a year-to-date summary: largest over- and
underspend categories, categories beyond the selected threshold, and a chart by
cost cluster. Monthly detail can show a selected month or all months. The
detailed table and CSV download are available in an expander. The PO status tab
shows one selected month-end snapshot, with remaining and used percentages and
a text flag when a PO has a negative remaining balance.

The variance formula is `Actual_EUR - Forecast_EUR`; percentage is variance
divided by forecast. See [calculations.md](calculations.md) for exclusions,
grouping, mappings, and zero-forecast behavior.

## Project layout

```text
AGENTS.md
README.md               # remaining hand-in item
pyproject.toml
app.py
pennypincher/
  __init__.py
  loaders.py
  variance.py
  po_status.py
  formatting.py
  theme.py
tests/
  test_loaders.py
  test_variance.py
  test_po_status.py
  test_formatting.py
  test_project_setup.py
data/
  sample/                 # read-only mock inputs
docs/
  DATA_DICTIONARY.md
  week1_brief.md
  plan.md
  architecture.md
  calculations.md
```

Number crunching and data loading belong in `pennypincher/`; layout and
interaction belong in `app.py`. The `README.md` explains how to run the app and
links to the project documentation. Screenshots will be added as submission
materials after the app's visual review.

## Running the project

The intended commands are:

```bash
uv run streamlit run app.py
uv run pytest
```

