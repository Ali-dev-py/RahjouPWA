# Manual factor-ready SMS

## Configuration

Set server-side environment variables and restart the application:

```
SMS_API_KEY=<key from your SMS panel>
SMS_SENDER=NEWS
```

Never put real keys in source control or browser code. The provider must authorize NEWS for the account. The integration uses POST https://api.payamakapi.ir/api/v1/SMS/Send with X-API-KEY and JSON From/ToNumber/Content. Redirects are rejected, timeout is 20 seconds, and no automatic retries occur.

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

Django system/template checks, absence of tracking models and scheduler commands, and JavaScript syntax are checked for this removal. No live SMS is sent during testing. Production must allow outbound HTTPS to api.payamakapi.ir and permit the NEWS sender. Actual delivery and browser/mobile visual verification remain deployment checks.
