/* Record locally, persist once, then transcribe the saved report with retry support. */
(() => {
    'use strict';
    const panel = document.querySelector('[data-crm-recorder]');
    if (!panel) return;
    const find = name => panel.querySelector(`[data-${name}]`);
    const start = find('record'), stop = find('stop'), save = find('save'), file = find('audio-file');
    const status = find('recorder-status'), busy = find('busy'), preview = find('audio-preview');
    const csrf = panel.querySelector('[name=csrfmiddlewaretoken]').value;
    let recorder, stream, chunks = [], blob, blobUrl, timer, elapsed = 0, pending = false, transcribeUrl = '';
    const fa = text => String(text).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
    const message = (text, error = false) => { status.textContent = text; status.classList.toggle('text-danger', error); };
    const releaseMic = () => { stream?.getTracks().forEach(track => track.stop()); window.clearInterval(timer); };
    const lock = value => {
        pending = value; busy.hidden = !value; panel.setAttribute('aria-busy', String(value));
        start.disabled = value; file.disabled = value; save.disabled = value || !blob;
    };
    function selectBlob(value) {
        if (!value || !value.size || value.size > 10 * 1024 * 1024) { blob = null; save.disabled = true; preview.hidden = true; message('فایل خالی است یا از ۱۰ مگابایت بیشتر است.', true); return; }
        blob = value; transcribeUrl = ''; save.textContent = 'ذخیره و تبدیل به متن';
        if (blobUrl) URL.revokeObjectURL(blobUrl);
        blobUrl = URL.createObjectURL(value); preview.src = blobUrl; preview.hidden = false; save.disabled = false;
        message('صدا آماده است؛ پس از بررسی، ذخیره کنید.');
    }
    start.addEventListener('click', async () => {
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { message('ضبط در این مرورگر در دسترس نیست. از انتخاب فایل صوتی استفاده کنید؛ اتصال HTTPS لازم است.', true); return; }
        start.disabled = true;
        try {
            stream = await navigator.mediaDevices.getUserMedia({audio: true});
            blob = null; transcribeUrl = ''; preview.hidden = true;
            if (blobUrl) { URL.revokeObjectURL(blobUrl); blobUrl = ''; }
            const mime = ['audio/webm;codecs=opus','audio/mp4','audio/ogg;codecs=opus'].find(type => MediaRecorder.isTypeSupported(type));
            recorder = new MediaRecorder(stream, mime ? {mimeType: mime, audioBitsPerSecond: 64000} : {});
            let failed = false, bytes = 0;
            chunks = []; elapsed = 0; find('timer').textContent = '۰۰:۰۰';
            recorder.addEventListener('dataavailable', event => {
                if (event.data.size) { chunks.push(event.data); bytes += event.data.size; }
                if (bytes > 10 * 1024 * 1024 && recorder.state === 'recording') recorder.stop();
            });
            recorder.addEventListener('stop', () => {
                releaseMic(); stop.hidden = true; start.disabled = false; file.disabled = false;
                if (!failed) selectBlob(new Blob(chunks, {type: recorder.mimeType}));
            }, {once:true});
            recorder.addEventListener('error', () => { failed = true; releaseMic(); stop.hidden = true; start.disabled = false; file.disabled = false; save.disabled = !blob; message('ضبط قطع شد؛ دوباره ضبط کنید یا فایل را انتخاب کنید.', true); });
            recorder.start(1000); stop.hidden = false; file.disabled = true; save.disabled = true;
            message('در حال ضبط… حداکثر ۵ دقیقه');
            timer = window.setInterval(() => {
                elapsed++; find('timer').textContent = fa(`${String(Math.floor(elapsed / 60)).padStart(2,'0')}:${String(elapsed % 60).padStart(2,'0')}`);
                if (elapsed >= 300) recorder.stop();
            }, 1000);
        } catch (_) { releaseMic(); start.disabled = false; message('دسترسی میکروفن ممکن نشد؛ مجوز مرورگر را بررسی یا فایل صوتی انتخاب کنید.', true); }
    });
    stop.addEventListener('click', () => { if (recorder?.state === 'recording') recorder.stop(); });
    file.addEventListener('change', () => selectBlob(file.files[0]));
    async function post(url, data) {
        const controller = new AbortController();
        const timeout = window.setTimeout(() => controller.abort(), 115000);
        try {
            const response = await fetch(url, {method:'POST', body:data, credentials:'same-origin', cache:'no-store',
                headers:{'X-CSRFToken':csrf, 'Accept':'application/json'}, signal:controller.signal});
            if (response.redirected) throw new Error('نشست شما پایان یافته؛ دوباره وارد شوید.');
            let result;
            try { result = await response.json(); } catch (_) { throw new Error('پاسخ سرور دریافت نشد؛ اتصال و نشست خود را بررسی کنید.'); }
            if (!response.ok) throw new Error(result.error || 'عملیات انجام نشد.');
            return result;
        } finally { window.clearTimeout(timeout); }
    }
    save.addEventListener('click', async () => {
        if (!blob || pending) return;
        lock(true); message('در حال ذخیره و تبدیل صدا…');
        try {
            if (!transcribeUrl) {
                const data = new FormData(); data.append('audio', blob, 'visit-audio');
                const result = await post(panel.dataset.uploadUrl, data); transcribeUrl = result.transcribe_url;
            }
            const result = await post(transcribeUrl);
            const transcript = find('new-transcript'); transcript.hidden = false; transcript.textContent = result.transcript;
            message('گزارش ذخیره شد و متن آماده است.');
            // Keep the saved report URL for safe retries; a new recording resets it.
            blob = null; transcribeUrl = ''; preview.hidden = true; file.value = '';
            if (blobUrl) { URL.revokeObjectURL(blobUrl); blobUrl = ''; }
            const link = document.createElement('a'); link.href = location.pathname; link.className = 'small d-block mt-2'; link.textContent = 'به‌روزرسانی تاریخچه'; transcript.append(link);
        } catch (error) {
            message(error.name === 'AbortError' ? 'پاسخ دیر شد؛ اگر صدا ذخیره شده، از تاریخچه برای تلاش دوباره استفاده کنید.' : error.message, true);
            save.textContent = transcribeUrl ? 'تلاش دوباره برای تبدیل' : 'ذخیره و تبدیل به متن';
        } finally { lock(false); }
    });
    document.querySelectorAll('[data-retry-url]').forEach(button => button.addEventListener('click', async () => {
        if (pending || recorder?.state === 'recording') return;
        lock(true); button.disabled = true;
        const row = button.closest('[data-report-row]');
        try {
            const result = await post(button.dataset.retryUrl);
            const text = document.createElement('p'); text.className = 'crm-transcript'; text.textContent = result.transcript;
            row.querySelector('[data-report-status]')?.remove(); row.prepend(text); button.remove();
            message('متن گزارش آماده شد.');
        } catch (error) { message(error.name === 'AbortError' ? 'پاسخ دیر شد؛ کمی بعد دوباره تلاش کنید.' : error.message, true); button.disabled = false; }
        finally { lock(false); }
    }));
    window.addEventListener('beforeunload', event => {
        if (pending || recorder?.state === 'recording' || (blob && !transcribeUrl)) { event.preventDefault(); event.returnValue = ''; }
    });
    window.addEventListener('pagehide', () => { releaseMic(); if (blobUrl) URL.revokeObjectURL(blobUrl); });
})();
