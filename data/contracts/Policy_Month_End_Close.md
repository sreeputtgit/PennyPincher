# Orvane Finance Policy: Month-End Close for Technology Spend

> Mock document. All companies, people and terms are fictional and were created for the PennyPincher course project.

| Field | Value |
|---|---|
| Policy owner | Orvane Technology Finance |
| Applies to | Cost centers CC41010, CC42010 and CC43010 |
| Effective | 1 January 2026 |

## 1. Purpose

This policy explains the journals Finance posts at each month end, so that actuals show the true monthly cost of each platform. It also lists the checks PO owners and Finance run before close.

## 2. Accruals (GL 695100)

- **When to accrue:** if a PO item's forecast for the month is **over €80,000** and its invoice has not posted by month end, Finance accrues the forecast amount at month end.
- **Reversal:** every accrual reverses automatically on the 1st of the next month.
- **Re-accrual:** if the invoice still has not arrived at the next close, Finance accrues it again. This repeats until the invoice posts.
- Accrual lines quote the PO number and carry the cost cluster of the underlying spend.
- **Every accrual must have a matching reversal in the next month.** An accrual with no reversal counts the same month's cost twice and must be corrected in the next close.
- Expected accrual cycles in 2026: Brightwell Analytics (invoices in arrears every month) and Vaultline (annual licence forecast in February, invoiced in March).
- An invoice that is re-accrued for 2 or more closes in a row is escalated to the PO owner as a **missing invoice**.

## 3. Project reclass (GL 690100, 690200, 690300)

- At month end, the project share of labour moves from the platform cost center to the projects as a negative (credit) line.
- GL 690100 is staff, 690200 is contingent workers and 690300 is external engagements. There is one line per project, labour type and month.
- The amount equals the month's forecast project share, so what remains on the cost center is run cost.
- **The reclass must post in the same month's close.** A reclass posted in a later month is labelled "LATE RECLASS" and makes the first month's run cost look too high and the later month's too low. Report both months with a note rather than as overspend.

## 4. Purchase order checks before close

1. **Over PO amount:** invoices must not exceed the PO amount, apart from rounding differences under €1. An over-PO balance goes to the PO owner to fix with a PO change or a vendor credit.
2. **PO running out:** when a PO's remaining amount is less than next month's forecast, the PO owner must request an increase before more work is done.
3. **Invoice after PO end date:** invoices dated after the PO end date are blocked until the PO owner confirms the contract allows them.
4. **Duplicate invoices:** the same vendor invoice reference must not post twice, even with different text.
5. **No forecast:** any contractor or engagement billing against a PO must be in the platform forecast. Spend with no forecast row is flagged to the platform head.
6. **Over the contract rate:** invoices above the SOW's agreed monthly fee or cap need an approved change request.

## 5. Normal patterns that are not errors

- Vendors that invoice in arrears (Corvid, Brightwell, Ravensworth, Tidemark, Halden & Moss and Vaultline) post a month after the service month. Their December 2026 invoices arrive in January 2027.
- Licences billed quarterly or annually (for example Chartwell BI, billed €12,000 a quarter against a €4,000 monthly forecast) create timing differences that even out over the billing period.
- Usage-based licences such as GeoTile vary month to month.
- Meridian may send two invoice lines for one contractor in a month (base plus overtime or rate adjustment).
- Vendor names can be spelled differently between invoices. Match on the creditor ID.
- About 10% of PO invoice lines have no PO number in the PO field. The PO then appears in the line text, or is matched by creditor ID and amount.
