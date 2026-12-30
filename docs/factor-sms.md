# Factor-ready SMS

Set these server environment variables (the same deployment mechanism as GISOO_API_KEY), then restart the application:

```
SMS_API_KEY=<key from your SMS panel>
SMS_SENDER=NEWS
```

Never put a real key in source control or browser code. No key is rendered into HTML. The provider must authorize the NEWS sender on the account. Per RestDocument.V1.4, this integration uses POST https://api.payamakapi.ir/api/v1/SMS/Send, X-API-KEY authentication, and JSON From/ToNumber/Content. Success requires Succeeded=true; acceptance is not a delivery guarantee. Provider delivery tracking is not implemented. Redirects are rejected to avoid forwarding the API key; requests have a 20-second timeout and are never automatically retried.

Only nonvisitors see the SMS icon on factor-list cards and may call its POST/CSRF-protected endpoint. Confirmation sends the prescribed factor-ready text to the customer's Mobile field, with customer name, factor number, Persian-digit date and net factor amount in rials matching the factor-list formula (quantity × price minus detail discounts minus master discount). Other costs are not added because the existing factor-list total excludes them. The message ends with the requested promise of dispatch within 24 hours. Missing/invalid mobiles produce an inline error box; phone numbers are not substituted. Iranian local, +98/0098 and Persian/Arabic digit mobile formats are normalized.

A 120-second cache guard limits repeated clicks per factor, including uncertain provider responses. Configure a shared Django cache for multiworker duplicate suppression; default local-memory caching is only per process. This is a best-effort guard, not durable exactly-once delivery. Network errors/timeouts may occur after acceptance: check the provider panel before retrying. An SMS failure never changes the factor. No permanent delivery log or automatic notification job is introduced.

Validation: Django/system/templates, mobile normalization and invalid-number rejection, mocked provider payload/authentication, success/failure interpretation, visitor denial, JavaScript syntax and diff checks passed. No live SMS was sent. This coding environment cannot reach the provider host under its outbound-network restrictions; production must permit outbound HTTPS to api.payamakapi.ir. Verify account credentials, sender permission, browser interaction and actual delivery using an explicitly approved test recipient after deployment.

## Delivery tracking and due reminders (supersedes the acceptance-only behavior above)

### Deployment required

Operational SMS metadata is now persisted in a separate managed `sms_notifications` app on the **default database**, not the unmanaged accounting database. Before using SMS after deployment:

```
python manage.py migrate sms_notifications --database default
python manage.py process_sms
```

The second command is a dry run (no sends or delivery queries). Configure a scheduled task every 15 minutes:

```
python manage.py process_sms --send
```

Use Windows Task Scheduler or cron with the deployed application's working directory, Python environment and environment variables. This task is **not installed automatically** by application code. All web workers and scheduled tasks must share the same persistent default database (including the same SQLite file/volume when using the existing default settings). Back up that database. A server restart must not discard it.

`SMS_REMINDER_HOUR=9` (default) means reminders may begin at 09:00 Asia/Tehran; polling occurs even before this hour. The scheduler may send later that same day after downtime, but never sends historical missed-day reminders automatically. No API keys, message contents or mobile numbers are stored in the tracking table. It stores event identity, customer/factor identity, reference, state and timestamps.

### Delivery states

Per the supplied PDF, delivery GET is `/SMS/Delivery/{refId}` with X-API-KEY. The response wrapper must have Status=true and a nonempty Deliveries array. Numeric entry Status=1 means delivered; 2/4/7/8 mean failure. 0/3/5/6/9/10 and undocumented shapes/codes remain pending: accepted/sent does not prove handset delivery. Boolean Status values inside delivery entries are not interpreted as numeric codes. Validate the provider's live Deliveries entry format on deployment; an unexpected schema stays pending rather than making a false delivered/failed claim.

The docs specify lookup availability **2–48 hours after sending**. The scheduled worker respects that window and checks pending entries at most every 15 minutes. After 48 hours unresolved records become unknown and are not resent. Unknown send responses/timeouts and interrupted sending claims are also never auto-retried: acceptance may already have occurred.

Factor SMS shows no success box and stays silent for accepted/pending/delivered/unknown outcomes. Confirmed provider rejection or delivery failure shows an error. Local validation errors (missing mobile/configuration) still show an error. A failed network/status lookup is not classified as an SMS failure. While open, the browser polls persisted status every minute for up to three hours; reopening the factor list checks the latest notification state. The scheduled worker performs provider requests; page views never send customer reminders or make delivery-provider requests.

### Automatic unpaid-factor reminders

The scheduled command reuses `payment_schedule` and its existing FIFO customer-account settlement calculations, cancellation/date rules, installments and fallback due dates. It does not trust raw installment PayPrice alone. Opening balances affect settlement but do not themselves generate factor reminder messages. Eligible unpaid installments trigger on exactly 7 days before due and the due day. Multiple installments of the same factor with the same due date form one event. The message amount is the factor's current overall unpaid balance. Different installment due dates can each trigger their own pair of reminders.

Seven-day text: customer name, then `۷ روز تا موعد تسویه فاکتور … به مبلغ … ریال مانده است.` Due-day text uses `امروز موعد تسویه فاکتور … به مبلغ مانده … ریال است.` Amounts/numbers use Persian digits. The existing NEWS sender and mobile validation apply. Missing/invalid mobile numbers are skipped and re-evaluated on subsequent task runs (no sending claim made).

A unique durable event key (factor + due date + 7/day0 stage) is claimed before the external send. Repeated/overlapping task runs cannot intentionally send the same event twice. Rejected and unknown outcomes are not automatically retried. A process crash after claiming can leave status `sending`; investigate in the provider panel before any administrative intervention. There is no automatic reset/resend feature.

The dues page shows up to the 100 latest confirmed due-reminder deliveries for the user's authorized factor set: **customer name and Jalali date/time only**, no content. Visitor visibility reuses the financial schedule's recorded-visitor rules. The timestamp is when delivery was confirmed by polling, not an exact handset timestamp (not provided by the documented response). Settled factors may still appear in delivery history if retained in the authorized financial schedule; deleted/canceled/excluded factors are not exposed.

### Verification

Temporary checks passed app migrations and drift checks; Django/templates; all documented delivery code classifications; unknown/rejected distinction; durable unique-event suppression; confirmed-history factor scoping; seven-day/day0 unpaid-only reminders; dry run with no provider calls; repeat-run safety; silent accepted/delivered UI and confirmed-failure feedback. API calls were mocked. No live SMS or delivery queries were performed. Provider schema, actual delivery, SQL Server-derived production due balances, task scheduling/shared storage, and mobile/browser verification remain deployment checks.
