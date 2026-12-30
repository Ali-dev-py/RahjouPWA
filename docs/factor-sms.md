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

## Removed features and deployment cleanup

At the user's request, the dues-page SMS-history section, SMSNotification runtime model, delivery polling/API route, scheduled reminder command, and automatic due reminders have been removed. No replacement file-based persistence is introduced. API-key settings, manual factor SMS, validation/permissions, confirmation, and silent accepted-send behavior remain.

1. Disable/remove any scheduled task invoking `python manage.py process_sms --send` before deployment. That command no longer exists.
2. Back up existing notification records if required.
3. Run:

```
python manage.py migrate sms_notifications --database default
```

Migration 0002 deletes the old notification table and its data on the **default database**, not the unmanaged accounting database. This deletion is intentional and permanent; reversing a migration cannot restore the old rows. The empty sms_notifications app and historical migration remain installed solely to let already-deployed installations apply cleanup safely. There are no active SMS tracking models afterward. Do not remove the migration-only app before applying cleanup. Fresh installations end with no tracking table as well.

No database cleanup is run against production by this code change itself. The provider's delivery API is no longer queried, and there are no automatic reminders or notification logs displayed.

## Verification

Django/system/template, migration-state and cleanup checks, mocked manual sending, validation/role checks and JavaScript syntax are used for verification. No live SMS is sent during testing. Production must allow outbound HTTPS to api.payamakapi.ir and permit the NEWS sender. Actual delivery and browser/mobile visual verification remain deployment checks.
