# FinOps mock data: data dictionary (FY2026)

Mock data for the capstone: a forecast vs actuals app plus a month-end PO agent. Every company, platform, vendor and product name is made up, and people are named after fairy-tale and nursery-rhyme characters, so nothing points to a real employer. Single country, all amounts in EUR, Jan to Dec 2026.

## Files

The three files arrive separately, as they would at work. Each Excel file also has a CSV copy in `csv/`.

| File | Grain | Rows |
|---|---|---|
| `Forecast_FY2026.xlsx` | person or item × squad × work bucket × month | 1,599 |
| `Actuals_FY2026.xlsx` | one GL line item (SAP style) | 1,044 |
| `PO_Report_FY2026.xlsx` | PO × monthly snapshot (12 snapshots stacked) | 432 (40 POs) |

Also included: `csv/po_monthly_snapshots/po_report_2026-MM.csv` (one file per month, to simulate the monthly refresh) and `generate_mock_data.py`, which rebuilds everything. It uses a fixed seed, so the output is identical on every run. Run it with `python generate_mock_data.py <out_folder>`.

## Org hierarchy

L1 company > L2 platform (one cost center each) > L3 department > L4 squad > person.

| L2 platform | Cost center | Head | L3 departments > L4 squads |
|---|---|---|---|
| Core Products Platform | CC41010 | Snow White | Product Engineering > Data Platform, ML Models; Customer Insights > Reporting |
| Commerce Platform | CC42010 | King Cole | Consumer Digital > Brand Web, Loyalty App; Commercial Analytics > Demand Insights |
| Operations Platform | CC43010 | Mad Hatter | Operations Solutions > Workflow Apps, Integration |

L1 is "Orvane Digital & Technology". There are 8 projects: PRJ-101 to 103 (Core Products), PRJ-201 to 203 (Commerce) and PRJ-301 to 302 (Operations). Each is flagged Capex or Opex.

**Headcount:** 20 employees (E1001 to E1020), 15 forecast contingent workers (C2001 to C2015) from 3 agencies, 10 external engagements (X3001 to X3010), 10 licenses (L4001 to L4010), 4 misc POs (M5001 to M5004), plus travel and small p-card purchases per platform.

## How the files link

| Link | Forecast | Actuals | PO report |
|---|---|---|---|
| Platform | `Cost_Center` | `Source_Cost_Center` | `Cost_Center` |
| PO | `PO_Number` | `PO_Number` (blank on ~10% of PO invoice lines: the PO is then only in `CoDoc_Line_Text`, or must be matched by `Creditor_ID` and amount) | `PO_Number` |
| Contractor | `Person_Name` + `PO_Number` | name only inside `CoDoc_Line_Text`, written in varied formats ("Rumpel Stiltskin - Mar 2026", "STILTSKIN, RUMPEL MAR-26", "CW R. Stiltskin 03/2026") | name in `PO_Description` |
| Vendor | `Vendor` | `Creditor_ID` (stable) + `Creditor` (name spelling varies, e.g. "BRIGHTWELL ANALYTICS") | `Vendor` |
| Employees | `Person_ID`, `Person_Name` | never shown: payroll is redacted and posted by category per cost center | n/a |
| PR number | never | never | `PR_Number` only |

## Key logic

**Forecast allocation.** Each person (or engagement) is split across squads with `Person_Squad_Pct`. Each squad's time is split across projects with `Squad_Bucket_Pct`, and the remainder is `RUN` (ops, support, discovery). `Effective_Pct = Person_Squad_Pct × Squad_Bucket_Pct` and `Forecast_EUR = Monthly_Full_Cost_EUR × Effective_Pct`. The rows for one person and month always add up to that month's full cost. Leave shows as `Work_Type = Leave`: employees are still paid, and the cost stays on the platform as run cost. Examples: Briar Rose is 10% ML Models, 50% Reporting and 40% leave all year. Mother Goose is on 100% leave Jun to Aug. Puss Boots starts in May. Red Hood leaves at the end of September. The Loyalty App squad moves from PRJ-201 to PRJ-202 in October (see the `Squad_Project_Split` tab).

**Reclass.** At month end, the project share of labour (employees, contingent and external engagements, `Work_Type = Project`) posts as a negative credit on the platform cost center. It uses GL 690100 (staff), 690200 (contingent) or 690300 (external), with one line per project, labour type and month. Amounts equal the summed forecast `Forecast_EUR` for that project, platform, hire type and month (the plan rate). What's left on the cost center is run cost. The text varies: "RECLASS MAR26 LABOUR STAFF -> PRJ-101 ...", "Month-end alloc to project prj 101 (CW) Mar", "Reclass ctr to WBS PRJ101 ...", "Labour cost transfer Unified Data Lake ...".

**Accruals.** When a PO item's forecast for a month is over €80K and its invoice hasn't been posted by month end, an accrual posts at month end (GL 695100, positive). It reverses on the 1st of the next month (negative). If the invoice still hasn't arrived, the amount is re-accrued at the next month end, and so on until it lands. The accrual lines carry the PO number and the cost cluster of the underlying spend. Text examples: "ACCR FEB26 Vaultline PO ... - inv not recd", "MONTH END ACCRUAL PO#...", "REV ACCR ...", "Auto-reversal month-end accrual ...", "RE-ACCR Sep svc PO ... still not invoiced (Oct close)".

**Invoice timing.** Some vendors bill in the same month (end of month). Others bill in arrears, in the following month: Corvid (contingent), Brightwell, Ravensworth, Tidemark, Halden & Moss and Vaultline. December service from arrears vendors lands in January 2027, so it isn't in the data. Invoice cycles: 1 invoice a month, biweekly (2 or 3 lines a month: Kestrel, Fernhill) or weekly (3 lines: Lumio). Meridian sometimes sends 2 lines a month for one contractor (base plus overtime or rate adjustment).

**Engagement lengths.** 12 months (Brightwell, Quayside, Copperline), 6 (Kestrel, Lumio, Tidemark), 3 (Northgate, Fernhill) and 2 (Ravensworth, Halden & Moss). The forecast only covers the active months.

**Licenses.** They range from €100 a year (DesignDock) to €400K a year (Vaultline Data Platform), billed monthly, quarterly, semi-annually or annually. Chartwell BI is forecast at €4K a month but invoiced at €12K a quarter, which is a timing variance, not an error. GeoTile is usage-based, so the amount varies each month.

**Staff payroll (redacted).** Each platform and month gets salaries 610100 (~70%), employer tax 610200 (~8%), social contributions 610300 (~12%), bonus accrual 610450 (~8%) and other personnel 610900 (~2%), with random spot awards on 610500. In March the prior-year bonus is paid out (610400), and the matching bonus accrual is released (negative 610450, so the net is about zero). In October there is a leaver final settlement on CC43010. Gross staff actuals land within about 2% of the employee forecast.

**Travel.** No PO, booked from expense reports (`Doc_Type = TR`). A report is either 1 line (650900) or 3 lines (hotel 650100, meals 650200, transport 650300) that share one `Reference` (ER number). The text names the traveller and the project, e.g. "Rpt 881104: for PRJ-203 Demand Sensing Pilot Bo traveled to Graz (hotel)".

**Misc.** PO-backed purchases (office supplies blanket PO, furniture, laptops and tablets, monitors) plus p-card items with no PO, such as keyboards, mice, printer paper and headsets.

## Columns

**Forecast** (`Forecast` tab): Forecast_Version, Month (YYYY-MM), Org_L1, Platform_L2, Department_L3, Squad_L4 ("Platform Shared" for licenses, travel and misc), Cost_Center, Hire_Type (Employee / Contingent Worker / External Engagement / License / Travel / Misc), Person_ID, Person_Name (person, engagement or item), Vendor, PO_Number, Person_Squad_Pct, Work_Bucket (project code / RUN / LEAVE), Work_Type (Project / Run / Leave), Project_Name, Squad_Bucket_Pct, Effective_Pct, Monthly_Full_Cost_EUR, Forecast_EUR, Capex_Opex. Other tabs: `Squad_Project_Split`, `Org_Hierarchy`, `Projects`.

**Actuals** (`Actuals` tab): Posting_Period (YYYY-MM), Posting_Date, Company_Code, Source_Cost_Center, Cost_Center_Name, GL_Account, GL_Account_Name, Cost_Cluster (Staff / Contingent Workforce / External Engagements / Licenses / Travel / Miscellaneous), Doc_Type (PY payroll, RE PO invoice, KR non-PO vendor or p-card, TR travel expense, SA GL journal for reclass, accrual and bonus release), Document_No, Reference (vendor invoice no. or expense report), PO_Number, Creditor_ID, Creditor, CoDoc_Line_Text (the free-text field that holds names, projects, and reclass or accrual wording), Amount_EUR (negative = credit). The `GL_Accounts` tab maps each GL to its group (Labour - Staff, Labour - Contingent, External Engagement, License, Travel, Misc, Reclass, Accrual).

**PO report:** Snapshot_Date (month end), PO_Number, PR_Number, PO_Type (Contingent Labour / External Engagement / Software License / Misc Goods), PO_Description, Vendor, Cost_Center, Platform, PO_Owner, Requester, Approver (platform head), PO_Created_Date, Start_Date, End_Date, PO_Status (Open, or Expired after the end date), PO_Amount_EUR, Invoiced_To_Date_EUR, Remaining_EUR, Invoice_Count, Last_Invoice_Date. A PO appears from the first snapshot after its creation date. Invoiced-to-date is the sum of PO invoice lines (`Doc_Type = RE`) posted up to the snapshot date; accruals don't count.

## Planted anomalies (answer key)

| # | Anomaly | Where to see it |
|---|---|---|
| 1 | **Missing invoice.** Quayside Commerce Labs never sends the September invoice (€85K). It's accrued in Sep, then reversed and re-accrued at each close through Dec. | PO 4500010021: €85K left on a fixed-fee PO. Actuals: GL 695100 RE-ACCR lines on CC42010. |
| 2 | **Overbilled PO.** Tidemark Engineering bills €68.4K (Jun service) and €72.2K (Jul service) against a €50K/month plan. | PO 4500010023: remaining is -€25.6K. |
| 3 | **Invoice after PO end date.** Northgate's PO ends 30 Jun, and a €6,240 "final travel & expenses" invoice posts on 12 Aug. | PO 4500010019, Reference 003-2026081 (also pushes the PO over its amount). |
| 4 | **Duplicate invoice.** Kestrel invoice 002-2026071 (€30,402.59) posts twice in July, on 14 Jul and 17 Jul, with different text. | Actuals Reference 002-2026071; PO 4500010018 goes over its amount. |
| 5 | **Contractor with no forecast.** Bigbad Wolf (Meridian) bills Sep to Dec on CC43010 with a real PO, but has no forecast rows and isn't part of any reclass. | PO 4500010016; "WOLF, BIGBAD SEP-26" etc. |
| 6 | **PO running out.** Tweedle Dum's PO is €170K for a contractor forecast at €16K/month for 12 months, and he bills extra hours from August. Remaining is €11.8K at the 30 Nov snapshot, under one month's burn, and goes negative in December. | PO 4500010005. |
| 7 | **Unreversed accrual.** Brightwell's May accrual (€95K) is never reversed in June, so May is counted twice once the invoice lands. | CC41010 GL 695100: no "REV" line for May in 2026-06. |
| 8 | **Late reclass.** Commerce's March reclass was missed and posts in April as "LATE RECLASS MAR26 ..." lines. | CC42010: March run cost too high, April too low. |

Expected, not anomalies: accrual and reversal cycles for Brightwell (arrears vendor, €95K/month) and Vaultline (€400K forecast in Feb, invoiced in Mar). Also the Chartwell quarterly vs monthly timing, arrears invoices showing up a month late, Meridian 2-line months, vendor name spellings, PO numbers missing from the PO column on some lines, and Lumio ending €0.02 off its PO through rounding.
