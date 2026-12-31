# Factor creation from warehouse orders

## Entry and source

Only nonvisitor users see the purple create-factor FAB on the factor list. The API independently enforces this role for list, preview and submit. The selector lists Tblorderstock records whose GOrderStockID is absent from SalefactorOrderStock.OrderStockId, using a case-normalized NOT EXISTS query. The source must have a GPrefactorID resolving to a sales pre-factor, nonempty valid product rows and a customer with a subdetail GUID. No extra status/date filter is applied to order eligibility.

Salefactororderstock was imported from the user-updated GitHub main model definition: GUID SalefactorOrderStockId primary key, SalefactorId and OrderStockId GUID strings. The existing local Salefactorghest model is retained without introducing a duplicate declaration.

Preview displays customer, warehouse, pre-factor number/date, current factor date, branch, recorded visitors, descriptions, products, quantities, prices, line discounts/other costs, line totals and factor total. All source fields are read-only except the user-supplied payment offset and prices that were zero in the source. Zero prices may remain zero. Submitted changes to originally nonzero-priced rows are rejected server-side. Persian/Arabic numeric input is normalized to decimal strings; nonfinite/negative/out-of-range prices and invalid day offsets are rejected.

## Atomic save

The source order/master/details/customer/order items/visitor associations are covered by a signed user-bound 30-minute snapshot. Submit rechecks eligibility and source data under a transaction and order/master row locks. SQL Server association-table TABLOCKX/HOLDLOCK serializes allocation across absent associations; SaleFactorMaster's corresponding table lock protects numeric max+1 factor numbers within the current accounting year. Six-digit minimum number width is retained.

The transaction inserts:

- SaleFactorMaster: initial status 1, MabnaKind=4 (explicitly set, overriding any copied source value), next number, current Tehran-local Jalali date and HH:MM, authenticated creator, customer/branch/inventory/order GUIDs, applicable pre-factor fields, description mappings and payment offset. Required legacy fields without source equivalents initialize to zero/false/empty text (Gregorian MiladiDate uses current timestamp). Old approval metadata is not copied.
- SaleFactorDetail: applicable source detail fields, new GUIDs, source quantities, locked or permitted user-entered prices, new factor/order links, row numbers and initial detail status 1. Required detail-only fields initialize to zero/false. Source pre-factor prices are not modified.
- SaleFactorToVisitor: copied recorded visitor IDs and percentages, linked to the new factor; initial commission amount zero, preserving the application's existing calculated commission reporting.
- SalefactorOrderStock: new link GUID with new factor GUID and selected order GUID.
- SaleFactorGhest: identity-aware sequential SaleFactorGhestID; new GSaleFactorGhestID; GhestNo=1; GhestPrice=factor total; PayPrice=0; UserCreate=0; DaryaftTypeCode=0; new factor master GUID; customer's GSubdetailID; fixed GAccID `B7CF7AA6-7EC2-4B8B-8825-E450656D03CB`; ShGhestDate=today plus entered days (Jalali YYYY/MM/DD); ShPayDate=''. Other GUID fields, including GCompanyID and GSaleFactorDetailID, use the zero GUID.

After every insert succeeds, the related pre-factor changes to status 5. Failure rolls back every insert and status update. Opening or canceling the modal writes nothing. A replay cannot create a second factor for the same order. No additional stock movement is posted: that already occurred during warehouse-order creation.

Line totals are quantity × price + other cost − discount. The final sum rounds half-up to integer rials for the installment's integer-money field. UI totals use fixed-point arithmetic. The permitted day offset is 0–36500; zero means today. Source changes invalidate preview; reopening refreshes it. An interrupted network response may have an uncertain outcome: check the factor list before retrying.

## Validation and deployment

Temporary SQLite tests passed Django/template checks, eligibility and preview without writes, complete master/detail/visitor/link/installment persistence, Persian input, zero-price edits, fixed-price tamper rejection, installment values/due-date arithmetic, pre-factor status 5, repeated/stale submissions, forced-failure rollback, and visitor denial. Temporary jsdom checks passed selector/preview loading, fixed and editable price rendering, Persian normalization, live totals, signed submission, inline error recovery and cancellation cleanup. JavaScript syntax and diff checks passed. No persistent tests were added.

Live SQL Server schema/identity/locking and external-writer concurrency, production accounting defaults/rounding, and browser/mobile layout remain deployment verification requirements. No live accounting data was written during checks.
