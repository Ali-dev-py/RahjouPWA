# Pre-factor approval and warehouse conversion

## List actions

Nonvisitor users see a green approval tick for sales pre-factors whose **master** status is 1 and whose GOrderStockID is null/blank/zero. Confirmation submits a CSRF-protected POST, locks/rechecks the master, sets status 2, and records the authenticated user's GuCode and Tehran-local Jalali approval date / HH:MM time. A reload replaces the action with «تبدیل به حواله انبار» and an inventory-out icon for master status 2. Detail-derived display statuses do not authorize actions. Visitors are denied server-side on preview and both mutations.

## Read-only warehouse preview

Opening the modal writes nothing. The selected pre-factor supplies customer, inventory and all quantities; no fields are editable. The proposed warehouse date is the current Jalali date, following inventory creation defaults. Source product rows are consolidated by product exactly as in inventory import. A signed, user-bound, 30-minute snapshot detects source changes before submission. Closing/canceling the preview writes nothing.

## Posting

The endpoint reuses `inventory_orders.save_order` without changing the existing inventory menu eligibility/defaults. Its source import still requires status 4. Under the same ledger/order write lock used by inventory posting, the new flow locks/rechecks status 2, validates server-derived quantities/inventory using `inventory.validate_payload`, and temporarily moves the source to status 4 inside the transaction. It calls the existing operation to perform stock checks, number allocation, customer-to-subdetail account lookup, warehouse master/item insertion, generated source descriptions, and SanadKala outgoing entries. It then stores the order GUID in PreFactorMaster.GOrderStockID. All writes commit together, or all roll back to status 2 on failure. A committed conversion cannot be replayed through this endpoint. Existing status-4 inventory-menu workflows remain unchanged.

The modal shows validation/stock errors inline. A network failure after submission can have an uncertain outcome; check the list before retrying. SQL Server locking/concurrent external desktop posting requires deployment verification.

## Product card presentation

Sale-request conversion product cards now use pale-blue surfaces and Persian row numbers that update on addition/removal. The read-only warehouse preview uses matching numbered cards.

## Validation

Temporary SQLite checks passed Django/templates, approval metadata, role enforcement, preview without writes, real existing inventory master/item/ledger posting, customer tafzil association, replay/stale-snapshot rejection, insufficient-stock rollback, and forced item-insert rollback. Existing inventory import status-4 criteria were verified unchanged. Temporary DOM checks passed approval confirmation, read-only preview, Persian row numbering, signed submission, error recovery/dismiss cleanup, and sale-request row renumbering. JavaScript syntax and diff checks passed. No persistent tests were added. Live SQL Server and real-device visual verification remain pending.

### Revoke approval

Status-1 approval uses a plain check icon; warehouse conversion uses `inventory_2`. Nonvisitors also see an undo action beside warehouse conversion for eligible status-2 pre-factors. After confirmation it locks/rechecks the master, returns status 2 to 1, and clears GOkBy/OkDate/OkTime. Linked warehouse orders, other statuses and visitor users are rejected. The existing snapshot validation rejects an already-open stock preview after approval is revoked. Temporary SQLite checks passed transitions, metadata clearing, invalid-state/linked-order rejection and visitor denial; Django/template, JavaScript syntax and diff checks passed.
