# Payment dues: calculated FIFO

This is a read-only allocation, not an accounting posting or proof of settlement.

- Use `Tblsanadrad.GSubDetailID` matched to the customer's `GSubDetailID`, as in customer detail. Payment type is deliberately ignored; no second payment source is added from tblDaryaft.
- Exclude cancelled ledger/voucher entries using the existing cancellation marker, and deleted vouchers. A description containing `افتتاحیه` contributes opening debit minus opening credit. Other positive credits form the payment pool. Opening net debt consumes credit first; opening net credit is carried forward.
- Allocate the pool once per customer counterparty to non-deleted, non-cancelled factors, oldest factor date first, then master ID and GUID. Unknown invoice dates sort first conservatively. Factor amounts follow the existing customer-detail calculation: quantity times unit price minus line and master discounts, floored at zero. Where details are absent, use installment amounts.
- Allocate each factor's paid amount to its installments by due date, installment number and GUID. Ignore the old installment PayPrice to avoid counting payment twice. Cap installment amounts at the factor total. An uncovered factor amount gets a synthetic due row using invoice date plus CreditDuration; invalid dates remain explicitly unknown.
- Allocate before visitor, branch, region, status and pagination filtering. Visitor visibility and reminders remain tied to the factor's recorded visitor. Paid rows never trigger reminders; unpaid overdue and next-seven-day rows do.
- Dates and amounts from the ledger are not written back. All positive valid credits are treated as available now, regardless of payment type, per the requested rule. This is not a historical as-of report or a check-clearance engine. Other non-opening debit adjustments are not treated as extra invoices.

Live SQL Server reconciliation and browser validation are required before relying on these estimates operationally, especially where customers share a counterparty, accounting periods overlap, or invoices have missing detail/schedule records.

## Factor list and reference date

The dues page displays one card per factor, not customer groups or separate installment cards. Customer-name search and visitor/branch filtering run after FIFO allocation. Visitor users cannot apply visitor/branch URL filters; attribution-based visibility remains server enforced. Sorting and both summary totals run before 20-factor pagination.

The Jalali reference date defaults to local today. The server-rendered calendar and editable date field require no extra JS/CDN. Factors dated after the reference date and credits posted after it are excluded. Ledger dates use voucher SanadDate, falling back to row CreatedDate; undated credits are excluded from date-based calculations. Existing opening-debt-first allocation is retained. Selecting a future day projects age/due status using payments already recorded through that day; it does not invent future receipts. This is not a historical audit: cancellation/deletion status reflects current source records, not historical status transitions.

A factor card shows the earliest unpaid installment date (earliest scheduled date if settled). Total remaining includes all unpaid installments; due remaining includes only unpaid installments whose due date is on or before the reference day. Unknown due dates are excluded from the due total, but remain in total remaining. Factor age uses SaleFactorDate. Equal sort values use factor GUID for stable pagination. Account-level opening debt is consumed by FIFO but is not added to factor-only totals.

## Dues list usability

Settled factors (remaining <= 0) are excluded before search suggestions, totals and pagination. Customer-name suggestions come from authorized unpaid factors after visitor/branch filtering, not from the entire customer directory. Search normalizes Persian/Arabic letter and digit variants, combining marks, spacing and zero-width joiners; all query words must match the customer name.

Optional overdue-day lower/upper bounds are inclusive and accept Persian digits. Setting either bound limits results to dated, due factors (zero includes today); future and unknown due dates are excluded. Reversed bounds are swapped. These filters apply before totals and pagination, without changing FIFO allocation.

Calendar month navigation and picking a day run locally using the browser's built-in Persian calendar, without fetching account data or submitting the form. The selected date is shown in Persian digits. Applying filters submits the selected date for server-side recalculation. No extra calendar library/CDN is required. Temporary validation covered template compilation, normalized search, settled exclusion, bounds, role restrictions, and calendar navigation/selection; real-browser and SQL Server reconciliation remain necessary.

## Unpaid opening balances and home summary

The schedule also returns separate unpaid opening-balance rows, once per counterparty. Customer loading is no longer limited to customers with factors, so opening-only customers are included. Positive opening debt less valid credits is shown as an explicitly labeled opening row; it is never counted as a factor. These rows share search, date, visitor and overdue-range behavior with the list. Opening rows have no inferred branch because the source customer ledger has no branch field. On the dues page, selecting a branch filters factors but retains unbranched opening balances. Those balances remain account-level, are not attributed to the selected branch, and still obey customer search, visitor authorization/selection, reference date and overdue bounds. Other document lists keep strict branch matching.

For visitors, opening balances use the customer's current `VisitorToCustomer` assignment. Factor visibility continues to use the factor's recorded visitor, as before; FIFO still includes other factors for the relevant customer before visibility filtering. Unassigned opening balances are visible to non-visitors only. Duplicate customer mappings to one counterparty do not duplicate the opening balance.

The home card sums installment amounts due through today plus remaining opening debt, and separately counts all visible factors with a positive remaining balance, including those not yet due. A partially paid factor counts once; opening balances do not increase the factor count. The same dated-ledger rules now apply on home and on the dues page.

The old reminder-list partial and reminder payload have been removed. No browser push subscription, permission prompt or push-delivery handler exists in the checked source; the service worker retains its offline/PWA caching behavior. No accounting records are changed.
