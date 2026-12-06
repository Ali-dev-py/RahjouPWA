# Payment dues: calculated FIFO

This is a read-only allocation, not an accounting posting or proof of settlement.

- Use `Tblsanadrad.GSubDetailID` matched to the customer's `GSubDetailID`, as in customer detail. Payment type is deliberately ignored; no second payment source is added from tblDaryaft.
- Exclude cancelled ledger/voucher entries using the existing cancellation marker, and deleted vouchers. A description containing `افتتاحیه` contributes opening debit minus opening credit. Other positive credits form the payment pool. Opening net debt consumes credit first; opening net credit is carried forward.
- Allocate the pool once per customer counterparty to non-deleted, non-cancelled factors, oldest factor date first, then master ID and GUID. Unknown invoice dates sort first conservatively. Factor amounts follow the existing customer-detail calculation: quantity times unit price minus line and master discounts, floored at zero. Where details are absent, use installment amounts.
- Allocate each factor's paid amount to its installments by due date, installment number and GUID. Ignore the old installment PayPrice to avoid counting payment twice. Cap installment amounts at the factor total. An uncovered factor amount gets a synthetic due row using invoice date plus CreditDuration; invalid dates remain explicitly unknown.
- Allocate before visitor, branch, region, status and pagination filtering. Visitor visibility and reminders remain tied to the factor's recorded visitor. Paid rows never trigger reminders; unpaid overdue and next-seven-day rows do.
- Dates and amounts from the ledger are not written back. All positive valid credits are treated as available now, regardless of payment type, per the requested rule. This is not a historical as-of report or a check-clearance engine. Other non-opening debit adjustments are not treated as extra invoices.

Live SQL Server reconciliation and browser validation are required before relying on these estimates operationally, especially where customers share a counterparty, accounting periods overlap, or invoices have missing detail/schedule records.
