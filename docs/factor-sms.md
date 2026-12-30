# Manual factor-ready SMS

## Configuration

Set server-side environment variables and restart the application:

```
SMS_USERNAME=<new vendor account username>
SMS_API_KEY=<ApiKey from Developers / Webservice settings>
SMS_SENDER=<dedicated sender number authorized on that account>
# Optional fallback lines authorized on the same account:
SMS_SUPPORT_ONE=
SMS_SUPPORT_TWO=
```

These credentials are for the **new SmartSMS vendor**, not the previous vendor. Replace the old key and `NEWS` sender with the new account's API key and dedicated numeric sender. Missing required settings stop sending before the provider request. Never put real credentials in source control or browser code.

Based on the attached `webservice-Smart.pdf` (REST pages 3–5), the integration uses **POST https://rest.payamak-panel.com/api/SmartSMS/SendMultiple** with JSON `username`, `password` (the API key, not the login password), `from`, `to: [mobile]`, `text: [message]`, and optional `fromSupportOne`/`fromSupportTwo`. One recipient is sent per request. SendMultiple is used rather than Send because the PDF gives its explicit JSON request/response and HTTP error contract. Authentication is in the HTTPS body, not X-API-KEY. The vendor may fall back to the supplied backup lines; the application itself never retries.

Success requires `ReqStatus` 1, exactly one Result entry, a matching Mobile, and a positive ID. This means **queued**, not handset delivery. HTTP 400 documented rejection codes and JSON rejection responses get safe local Persian errors (invalid credentials, invalid sender, insufficient credit, filtered text, public line restriction, links, missing opt-out, etc.). Raw vendor messages, credentials, mobile and message bodies are not logged or returned. Malformed replies, network errors, redirects and uncertain HTTP outcomes remain unknown rather than claiming success or failure. Redirects are rejected and the timeout is 20 seconds.

The PDF documents rejection code 15 for missing `لغو11` at the end of text. The application does not silently change the existing factor message or append opt-out instructions; this rejection is shown explicitly so the sender/account requirements can be resolved with the vendor. Code 7 may involve provider moderation; check the panel before retrying.

Only nonvisitors see the SMS icon on factor-list cards and may invoke the CSRF-protected POST endpoint. Confirmation sends the factor-ready message with customer name, factor number, date and net amount in rials matching the factor-list calculation. Iranian mobile formats (+98/0098/local, Persian/Arabic digits) are normalized. Missing/invalid mobiles and explicit send rejections show an inline error. Accepted sends show no success box. Unknown network/provider outcomes remain silent and are never described as confirmed failure or delivery. Acceptance does not prove handset delivery; use the provider panel to investigate before retrying.

The 120-second cache guard remains best-effort, per-process with the default local-memory cache. No durable send history or exactly-once guarantee exists. Factor data is not changed by sending SMS.

## Scope and deployment

Only manual factor-ready SMS is supported. There are no SMS tracking models, notification-history UI, delivery polling, automatic reminders, scheduler commands, or dedicated SMS migrations/apps. Existing manual SMS configuration and permissions are unchanged.

Disable any previously configured reminder scheduler task. No SMS-specific migration is required on fresh installations.

If a deployment previously installed the tracking feature, back up its notification data if needed and apply the cleanup migration from the preceding release (PR #101) **before upgrading to this version**. That preceding release can run:

```
python manage.py migrate sms_notifications --database default
```

This command belongs to the preceding release only; the app and migrations no longer exist in this version. Cleanup permanently deletes the tracking table and its rows. If already upgraded without cleanup, use the preceding release in a maintenance window or arrange database-administrator cleanup of the retired table. Removing the source folder alone does not delete an existing database table. No production database data is modified by this code change itself.

## Verification

Django system/template checks, absence of tracking models and scheduler commands, and JavaScript syntax are checked for this removal. No live SMS is sent during testing. Production must allow outbound HTTPS to rest.payamak-panel.com and authorize the configured dedicated/backup senders. Actual delivery and browser/mobile visual verification remain deployment checks.


## New-vendor verification

Use mocked API responses during development; do not send to real customers as a test. Validate username/API key, dedicated sender ownership, optional fallback lines, provider opt-out requirements and outbound HTTPS access in deployment. No old vendor endpoint/header or NEWS default is used. No models, migrations, automatic reminders or delivery-history features are introduced. The documented GetDeliveries endpoints are intentionally not used, preserving manual-only scope.
