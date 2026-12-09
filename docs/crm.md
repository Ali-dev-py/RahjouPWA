# CRM customer visits

## Deployment

- The unmanaged `VisitReports` table supplied in `core/models.py` must already exist on the `plus` SQL Server database. The application does not create/alter desktop-system tables.
- `VisitId` is the database-generated `BigAutoField` PK; `SalespersonId` is the authenticated active visitor's **integer `View_AllVisitors.VisitorID`**, not the user GUID or customer GUID. Verify that mapping against the production schema before enabling recording.
- Set `GISOO_API_KEY` in the server environment (see `.env.example`). Never put credentials in templates, JavaScript, Git, or logs. Rotate keys disclosed outside your secret store. No key is bundled with the app.
- Default endpoint: `https://gisoo.pro/api/v1/audio/transcriptions`; the documented `https://ir.gisoo.pro/api/v1/audio/transcriptions` is also supported via `GISOO_TRANSCRIPTION_URL`. Allow outbound HTTPS to the selected host from production. API contract: authenticated multipart `file`, `model=scribe-v2`, `language=fa`, `response_format=json`; consume the response's `text`.
- A synchronous transcription request allows 90 seconds for the provider. Configure the application/proxy request timeout above that (for example `gunicorn config.wsgi:application --timeout 150 --threads 2`). Cold transcription still occupies a worker; a task queue is intentionally not introduced yet. The browser waits up to 115 seconds and provides saved-report retries.
- Configure a reverse-proxy upload limit around 12 MB (for example `client_max_body_size 12m` in nginx). App-level audio limit is 10 MiB, and recordings stop at five minutes. Files spool to a temporary file above 1 MiB. Accepted formats: WebM, Ogg, WAV, MP3 and MP4/M4A. Header signatures and byte counts are checked server-side; a full codec/duration decoder is not bundled.
- Browser microphone access requires HTTPS or localhost and microphone permission. Safari can use MP4 recording; file selection is available when recording is unsupported. Obtain consent for voice recording and sending it to the transcription provider. Apply your retention/backup/encryption policy to sensitive audio and transcripts in SQL Server.

## Access and customer lifecycle

- The bottom navigation links to پیگیری مشتری. ثبت گزارش lists/searches the signed-in user's visible customers (including prospects), with 24 per page. برنامه ها is a non-editing coming-soon page. Existing visitor-to-customer server restrictions apply to every CRM history, upload, audio and conversion route. Non-visitors can view all customers; recording requires a uniquely resolved active visitor account.
- The standard customer directory and standard `_customers()` consumers now require `CustTypeCode=2`; CRM explicitly opts into prospects. Reports cannot bypass this scope by submitting another customer GUID.
- Prospect creation reuses normal customer-form validation and location/visitor pickers. It uses `CustNo=0000`, `SaleStatus=0`, `CustTypeCode=1`, `GCrmIndustryID=239548F6-5780-48AA-B588-63E646DA1541`; `GSubDetailID` and `GCompanyID` on the customer remain NULL. No accounting subdetail is created. Customer group and visitor association are retained, and visitor accounts are assigned automatically as in standard creation.
- Conversion is a GET form plus explicit confirmation and a CSRF-protected POST. It fills/validates the normal creation fields, allocates a real customer number and accounting subdetail, sets the normal customer flags/company, and preserves the original customer GUID, audit creation fields, balances and reports. Repeated conversion does not create a second customer. SQL Server table locks serialize customer/subdetail number allocation; live desktop-writer behavior still needs validation.

## Voice processing

1. Record locally, preview, then save; nothing is sent before the user presses save.
2. A POST stores the audio bytes, exact size, selected customer GUID, authenticated numeric visitor ID, and Jalali `YYYY/MM/DD` strings in `VisitDate` and `CreatedAt`. Status starts `pending`; summary/transcript are initially NULL.
3. The client receives the new report ID, then calls a separate transcription POST. Atomic conditional status update claims `transcribing`, preventing parallel provider calls for that report. Existing transcripts are returned without another provider call.
4. On success, persist transcript and return to `pending`; summary stays NULL for the future summarization stage. On provider failure set `failed`; retry acts on the same saved report, not a new audio upload. If the application is force-killed while status is `transcribing`, an operator must verify the old request ended before resetting that row to `failed` for retry. No automatic recovery/queue is claimed.
5. History is paginated (15 entries) and defers the audio binary column. Audio playback fetches one authorized report on demand with `preload=none`. Text is escaped in templates and inserted with `textContent` in the browser. The service worker excludes `/crm/`; responses are private/no-store. No transcription key or provider error body reaches the browser.

If an upload's network response is lost, check history before sending the recording again. Without a client-id column in the supplied table, upload-level cross-request idempotency is not guaranteed; transcription retries on a known report ID are idempotent. History follows customer visibility, while transcription retries are restricted to the report's original visitor.

## Validation

Temporary isolated SQLite checks exercise prospect constants, no accounting creation for prospects, voice persistence, failure/retry without duplicate reports, API multipart fields/model/language, conversion/account creation and history preservation, repeated conversion, access denial and malformed uploads. Django checks/templates and JS syntax are also validated. No persistent test suite is added, following repository policy. Production SQL Server triggers/identity columns, provider availability, real microphone/browser behavior, and mobile layout require staging verification. The provider was mocked in validation; no live transcription or customer data was sent.

## Chat and summary stage

The customer page now uses chronological chat bubbles (within each paginated history page), a customer-name header and a fixed composer above bottom navigation. Only summaries are rendered in chat; legacy transcript-only reports show a processing/retry placeholder, not the raw transcript. Tapping a summary opens a modal with the original audio, custom play/pause, seek and playback-speed controls. Audio is loaded on demand and stopped when the modal closes.

Hold the bottom-right microphone to record, release to finish, or slide upward 60 px to lock recording. A lock button and explicit stop control are also provided; keyboard Enter/Space toggles locked recording. Recordings are never auto-sent. Preview, delete and send are separate actions; the file picker remains available. Five-minute/10 MiB limits and microphone release are retained. Real iOS/Android pointer gestures require staging testing.

After transcription is saved, the same report is marked `summarizing` and sent server-side to `https://gisoo.pro/api/v1/chat/completions` using the same GISOO_API_KEY, `gpt-4o-mini`, the specified Persian summary prompt, temperature 0.2 and max_tokens 1000. The response `choices[0].message.content` is stored in Summary; completed reports use status `completed`. Summary must be nonempty and fit the existing 1000-character column; truncated/oversized provider output is rejected rather than silently cut. Failed summaries retain transcript/audio and retry only summarization. Existing completed summaries return without any provider call. Busy `transcribing`/`summarizing` reports are not claimed twice.

Allow application/proxy timeouts above the combined 180-second maximum for the two provider calls (e.g. Gunicorn `--timeout 220`); the browser allows 205 seconds. This remains synchronous, not a background queue. A process killed in either busy state needs the previously documented operator recovery. No real API calls were made during validation: model/prompt/body, summary persistence, failure recovery and reuse of saved transcripts were checked with mocked provider responses.
