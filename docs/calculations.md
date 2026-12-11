# Week-one calculations

This page records the number rules used by the app. Amounts remain in euros;
actuals keep their finance-system signs, so negative credits reduce actuals.

## Loading and mappings

The loader reads four inputs: the `Forecast` sheet, the `Actuals` sheet, the
`PO_Snapshots` sheet, and `actuals_gl_accounts.csv`.

### Forecast hire type to actual cost cluster

| Forecast `Hire_Type` | Added forecast `Cost_Cluster` |
|---|---|
| Employee | Staff |
| Contingent Worker | Contingent Workforce |
| External Engagement | External Engagements |
| License | Licenses |
| Travel | Travel |
| Misc | Miscellaneous |

### GL group

The loader joins `GL_Group` from the CSV onto actuals using `GL_Account`. The
join must be many-actuals-to-one-mapping: every actuals GL account must have one
mapping, and adding the group must not change the actuals row count. The
actuals `Cost_Cluster` column is retained as provided.

## Forecast versus actuals

1. **Exclude journal groups:** remove actuals whose `GL_Group` is `Reclass` or
   `Accrual`. This is the week-one comparison rule agreed for the app.
2. **Match cost centers:** forecast `Cost_Center` matches actuals
   `Source_Cost_Center`. The platform for an actuals cost center comes from the
   forecast's cost-center-to-platform mapping. A missing or ambiguous match is
   an input error.
3. **Group both sides:** total forecast and actuals by month, cost center,
   platform, and cost cluster. Forecast months come from `Month`; actual months
   come from `Posting_Period`.
4. **Keep unmatched groups:** combine the grouped data with an outer join. A
   forecast-only group gets actuals of zero; an actuals-only group gets forecast
   of zero.

For each group:

```text
Variance_EUR = Actual_EUR - Forecast_EUR
Variance_Pct = Variance_EUR / Forecast_EUR * 100
```

Positive variance means actuals are above forecast. Negative variance means
actuals are below forecast. If forecast is zero, variance percent is blank
because division by zero is undefined. A row crosses the selected threshold
when `abs(Variance_Pct) > threshold`.

### YTD summary

The YTD summary totals the selected months by cost cluster. It calculates the
percentage from the cluster's total variance divided by that cluster's total
forecast; it does not average monthly percentages. Headline percentages use the
same rule on the total filtered forecast and actuals.

### Monthly detail

Monthly detail reuses the same cost-center, platform, and cost-cluster totals.
It can show one selected month or all months in the selected month range.
The on-screen table rounds euro amounts to whole euros; the downloaded CSV
retains full source precision.

## Purchase order status

For the selected month-end snapshot (latest snapshot by default):

```text
Percent_Used      = Invoiced_To_Date_EUR / PO_Amount_EUR * 100
Percent_Remaining = Remaining_EUR / PO_Amount_EUR * 100
Over_PO_Amount    = Remaining_EUR < 0
```

Zero-value POs have no percentage. The table starts sorted from highest to
lowest percent used and retains the last invoice date. A negative remaining
balance is labeled “Over PO amount”; no 90% usage warning is used.

## Data checks

The sample workbook checks currently cover these row counts:

| Input table | Rows |
|---|---:|
| Forecast | 1,599 |
| Actuals | 1,044 |
| GL account mapping | 22 |
| PO snapshots | 432 |

For each `Person_ID` and `Month`, summed `Forecast_EUR` must equal
`Monthly_Full_Cost_EUR`. Tests also check required columns, complete GL joins,
all forecast category mappings, variance signs and percentages, and PO snapshot
selection and status flags.
