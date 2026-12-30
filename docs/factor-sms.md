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
