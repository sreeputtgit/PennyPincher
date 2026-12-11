# PennyPincher week-one architecture

The app keeps file reading and number calculations in `pennypincher/`, while
`app.py` handles the Streamlit layout and user controls.

```mermaid
flowchart LR
    subgraph Inputs[Sample files or uploaded replacements]
        F[Forecast_FY2026.xlsx<br/>Forecast sheet]
        A[Actuals_FY2026.xlsx<br/>Actuals sheet]
        G[actuals_gl_accounts.csv<br/>GL account mapping]
        P[PO_Report_FY2026.xlsx<br/>PO_Snapshots sheet]
    end

    L[pennypincher/loaders.py<br/>Read, validate, enrich]
    V[pennypincher/variance.py<br/>Forecast vs actuals]
    PO[pennypincher/po_status.py<br/>Month-end PO calculations]
    UI[app.py<br/>Streamlit filters and screens]

    F --> L
    A --> L
    G --> L
    P --> L
    L -->|Forecast with Cost_Cluster<br/>Actuals with GL_Group| V
    L -->|PO snapshots| PO
    L --> UI
    V --> UI
    PO --> UI

    UI --> Y[YTD insights and variance chart]
    UI --> M[Monthly detail and CSV download]
    UI --> S[PO status by selected snapshot]

    T[pytest checks] -. validates .-> L
    T -. validates .-> V
    T -. validates .-> PO
```

## Module roles

- `pennypincher/loaders.py` reads the four inputs, checks required columns,
  adds the forecast-to-actual cost-cluster mapping, and joins `GL_Group` onto
  actuals by `GL_Account`.
- `pennypincher/variance.py` matches actual and forecast cost centers, removes
  the excluded GL groups, and calculates variance by month, platform, cost
  center, and cost cluster.
- `pennypincher/po_status.py` selects one month-end PO snapshot and calculates
  percent used, percent remaining, and the over-PO flag.
- `app.py` displays the sticky filters, YTD summary, monthly detail, downloads,
  and PO status screen.
- `tests/` checks loader behavior and the variance and PO calculations without
  requiring the Streamlit screen.
