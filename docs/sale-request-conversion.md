# Sale request → pre-factor

The sale request list shows «تبدیل به پیش فاکتور» beside card actions for numeric statuses 1, 2 and 3, only to nonvisitor users. Both draft retrieval and submission enforce the role and numeric status on the server.

After confirmation, a modal displays the source request number/date and fixed customer, branch, inventory, optional visitor, descriptions, and product rows. Products can be added/replaced/removed, quantities and row descriptions changed, and row discounts/other costs edited. Customer and unit prices are read-only. Existing products retain their source request prices; added products use the same latest non-null Statementprice → Tblkala.selprice → zero catalog rule as sale request creation. Submitted price/customer values are not trusted. Duplicate products are rejected.

## Cancellation and transaction boundaries

Opening, editing, closing, abandoning, or canceling a draft writes nothing. To meet the requirement that cancellation at any step restore the original state, the requested initial approval is deferred until final submission. A successful submission performs all steps in a single `plus` transaction:

1. Lock and re-read the request; verify eligible status, no linked existing pre-factor, and a signed one-hour source snapshot bound to the authenticated user. A changed source requires reopening the modal.
2. If the source status is 1, set status 3, authenticated Tua_user.GuCode in GOkBy, and Tehran-local HH:MM in OkTime. Statuses 2/3 retain their existing approval metadata.
3. Allocate the next numeric PreFactorNo for the current Jalali accounting year and sales (IsBuy=0), retaining a minimum six-digit width. On SQL Server a transaction-scoped TABLOCKX/HOLDLOCK on PreFactorMaster serializes numbering, including an empty accounting year.
4. Insert PreFactorMaster with status 1, FactureType=2, ForceVAT=0, IsBuy=0; customer/source GUID links; edited branch, inventory and description; authenticated creator; current Jalali date/time. ReceiptTypeCode=1, TypeSaleCode=7, TransferLocationCode=3, IsPersonal=0, CurrencyRate=1 match sale request creation. Relevant common master metadata and supplemental descriptions are preserved.
5. Insert detail rows with new identifiers, edited values, locked server prices and selected inventory. Existing shared row metadata is copied; new rows use status 1, CanChangeUnitPrice=0, CanChangeAward=0, PishDaryaftPrice=0, CurrencyRate=1. Source request items are not rewritten.
6. If a visitor is selected, insert PreFactorToVisitor with numeric/GUID associations and that visitor's current commission. Empty visitor means no association.
7. Set the original request status to 5 and commit.

Validation and persistence failures roll back all writes, including approval metadata and numbering. Successful conversion cannot be canceled retroactively. During final submission dismissal/editing is disabled. An interrupted network response can have an uncertain outcome; the UI advises checking the list before retrying. A replay after successful persistence cannot create another pre-factor for that request through this endpoint.

## Verification

Temporary SQLite checks passed: Django system/templates, no writes on draft retrieval/cancellation, complete conversion and configured defaults, original prices versus added-product catalog prices, visitor association/removal, sequential numbers, repeat rejection, rollback after forced detail failure, stale draft rejection, and visitor-role denial. Temporary jsdom checks passed confirmation cancellation, draft display, read-only customer/prices, replacement-product pricing, POST without client prices, validation recovery and dismiss cleanup. JavaScript syntax and diff checks passed. No persistent test modules were added.

Deployment verification is still required against the actual SQL Server schema/triggers, concurrent submissions and external desktop writers, accounting number conventions, and real-browser/mobile modal layout. No live accounting data was written during validation.

### Persian display and totals

The modal displays request numbers/dates, catalog labels, unit prices and editable numeric fields with Persian digits. Numeric fields accept Persian/Arabic/Latin digits (including decimal quantities); the submitted payload normalizes quantities and amounts to the server's ASCII decimal format. Prices remain server-controlled. The modal shows the original request total and a live draft pre-factor total (quantity × unit price − discount + other cost), recalculated on edits, product changes and row removal. Display arithmetic uses fixed-point BigInt to avoid floating-point money errors and rounds final totals to integer rials. These displayed totals do not change accounting persistence rules.

Temporary DOM checks passed Persian display/input, fractional quantity edits, normalized payloads, original/live totals and row-removal recalculation. Django system and relevant template checks passed. Real browser/mobile visual checks remain pending.
