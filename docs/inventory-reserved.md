# Reserved inventory

The Inventory menu includes **موجودی رزرو شده** at `/inventory/reserved/`, protected by the same inventory role gate as existing stock balances (visitors cannot access inventory).

Select a `Tblinv` warehouse. The read-only report sums `Salerequestdetail.Quantity` per product for that warehouse's sale requests whose status labels are exactly the registered/approved groups (ثبت شده / تائید شده, including common spelling variants). Status codes are resolved from `Salerequeststatus`, not assumed numeric codes. Converted-to-prefactor, follow-up and all other statuses are excluded. Requests with a nonempty cancellation date are excluded. No financial-year restriction is added: all matching requests are considered. The display contains only product name and reserved quantity, not prices, amounts, request details or available-stock calculations. Quantities use the stored Quantity field, not a count of detail rows. The report does not reserve or change stock in the database.

Master/detail matching uses the request GUID; older detail rows without a GUID can match by numeric request ID. EXISTS avoids duplicate aggregation from a join. Product metadata lookups are batched; decimals are retained.

Existing **موجودی کالا** now displays every matching balance row on one page, retaining warehouse/search filters and numeric sorting. Its existing stock calculation and financial-year scope are unchanged. Old page query parameters are ignored. Large warehouses will therefore generate larger responses as requested.

Temporary SQLite checks passed for registered/approved inclusion, converted/follow-up exclusion, warehouse and cancellation scope, decimal totals, integer-link fallback, empty results, and all 75 sample stock rows rendered without pagination while retaining sorting. Django system/template and diff checks passed. Production SQL Server execution and browser verification remain pending.
