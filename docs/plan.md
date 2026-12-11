# PennyPincher project plan

This is the working record of the project: what week one started with, how the
design changed, and what is ready for the course hand-in. The six-week course
plan has not been supplied, so later-week ideas are recorded as ideas rather
than invented milestones.

## Project purpose

PennyPincher is a small FinOps app for comparing a monthly forecast with
finance actuals and checking purchase order balances. The course project will
grow week by week. Week one stays focused on loading the mock files, showing
forecast-versus-actual differences, and showing PO status.

## Week one: starting point

The initial brief described:

- Three FY2026 workbooks: forecast, actuals, and PO snapshots.
- A Streamlit app with two tabs: variance and PO status.
- Platform, month-range, and cost-cluster filters in a sidebar.
- Headline totals for forecast, actuals, euro variance, and variance percent.
- A monthly variance table, a forecast-versus-actual chart, and a PO table for
  a selected month-end snapshot.
- A user-selected variance threshold, initially imagined as 10%, to highlight
  larger differences.
- Sample files loaded by default, with an option to upload replacement files.
- A filtered variance download. A generated paragraph summary was a nice-to-have
  for later, after OpenAI access is available.

## Week one: current app

- The loader reads four inputs: the forecast workbook, actuals workbook, PO
  workbook, and `actuals_gl_accounts.csv`. Sample inputs load by default;
  replacing them requires all four uploads.
- The variance tab opens with YTD insights and a category chart. Monthly detail
  can show one month or all months. The detailed table and CSV download are
  available in an expander.
- The PO tab selects a month-end snapshot and shows PO amount, invoiced amount,
  remaining amount, remaining percent, used percent, last invoice date, and PO
  status. Negative remaining balances are labeled as over the PO amount.
- Values in the UI use compact euro amounts such as `€35K` and `€1.3M`. Table
  amounts are rounded to whole euros; the CSV keeps the source precision.
- The calculation choices and formulas are documented in
  [calculations.md](calculations.md). The data flow is in
  [architecture.md](architecture.md).

## Design iterations

| Area | Started with | Iteration and reason | Current choice |
|---|---|---|---|
| Filters | Sidebar multiselects for platform and cost cluster | In the IDE preview the sidebar was hidden until opened, and opening it covered or squeezed the results. The selected multiselect chips also hid long category names and were awkward to change. | Filters sit in a sticky panel on the main page. Platform and cost cluster use wrapped multi-select pills; the month range, threshold, and view switch are visible in the same panel. |
| Uploads | Upload widgets at the top of the sidebar | Uploads are rarely needed because the app starts with the supplied samples. | Four upload widgets are tucked into a collapsed “Replace sample files” section. |
| Variance view | Monthly table shown as the main view | A full year of rows looked like a spreadsheet and hid the largest differences. | YTD summary shows the largest over- and underspend, categories beyond the threshold, and a chart by cost cluster. Monthly detail remains available for one month or all months; the full table is optional. |
| Amounts | Full euro amounts with cents in large headline metrics | Long totals were difficult to scan and were clipped in the IDE preview. | Headline and insight amounts use compact `K`/`M` notation. The table rounds to whole euros, while downloads retain cents. |
| Filter controls | Dropdown multiselects | It was difficult to see all available and selected categories, especially names such as “External Engagements” and “Contingent Workforce.” | Wrapped pills show every platform and cost cluster and its selected state. A segmented control distinguishes YTD summary from monthly detail. |
| Colors | Yellow variance row fills and red PO row fills, then stronger contrast colors | The repeated local color changes looked inconsistent and the table header and highlights did not read well in both themes. | Tables use Streamlit's native theme. Variance status is written in text instead of filling entire rows. Chart semantic colors are centralized in `pennypincher/theme.py`. |

## Week-one implementation milestones

1. Created the Python/uv project scaffold and a minimal Streamlit entry point.
2. Added a loader for the three Excel workbooks and the GL mapping CSV. It
   validates required columns, joins GL groups to actuals, maps forecast
   categories to actual cost clusters, and checks sample row counts and
   forecast monthly totals.
3. Added variance calculations and tests.
4. Added PO snapshot calculations and tests.
5. Connected those functions to the Streamlit filters, insights, charts, table,
   upload controls, and downloads.
6. Refined the filters, summary/detail views, amounts, and theme behavior based
   on reviewing the running app.

## Submission checklist

- [x] App code and calculation tests exist; latest test run: 36 passed.
- [x] README with run instructions and project links.
- [ ] Screenshot for each visible build milestone.
- [ ] Demo video after the final app review.
- [ ] Google Docs style write-up, shared for link access.
- [ ] Course submission form completed.
- [ ] Public GitHub repository prepared and shared.

The workspace is not currently a Git repository. A local commit and a GitHub
push are separate steps; ask before pushing to GitHub.

## Later-course ideas, not week-one work

Ideas mentioned for later include month-end owner nudges, a data question-answer
agent, tracing and events, investigating gross spend, and an LLM-generated
summary. They are not part of the week-one implementation.
