/* Chat composer: pointer hold, slide-to-lock, persist once, summarize with safe retries. */
(() => {
    'use strict';
    const $ = (name, root = document) => root.querySelector(`[data-${name}]`);
    const fa = value => String(value).replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
    const time = value => { const seconds = Number.isFinite(value) ? Math.floor(value) : 0; return fa(`${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2,'0')}`); };
    function player(audio, play, seek, label) {
        const icon = value => { play.querySelector('span').textContent = value; play.setAttribute('aria-label', value === 'pause' ? 'توقف پخش' : 'پخش صدا'); };
        play.addEventListener('click', () => {
            if (!audio.paused) audio.pause();
            else audio.play().catch(() => { if (label) label.textContent = 'پخش ممکن نشد؛ دوباره تلاش کنید.'; });
        });
        audio.addEventListener('play', () => icon('pause'));
        audio.addEventListener('pause', () => icon('play_arrow'));
        audio.addEventListener('ended', () => icon('play_arrow'));
        audio.addEventListener('timeupdate', () => { seek.value = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.currentTime / audio.duration * 100 : 0; if (label) label.textContent = time(audio.currentTime); });
        audio.addEventListener('emptied', () => { seek.value = 0; icon('play_arrow'); });
        seek.addEventListener('input', () => { if (Number.isFinite(audio.duration)) audio.currentTime = audio.duration * Number(seek.value) / 100; });
    }
    const dialog = $('voice-dialog'), voice = $('voice-audio');
    player(voice, $('voice-play'), $('voice-seek'), $('voice-time'));
    $('dialog-close').addEventListener('click', () => dialog.close());
    dialog.addEventListener('close', () => { voice.pause(); voice.removeAttribute('src'); voice.load(); });
    voice.addEventListener('error', () => { $('voice-error').textContent = 'دریافت صدا ممکن نشد؛ اتصال و دسترسی خود را بررسی کنید.'; });
    $('voice-speed').addEventListener('click', event => { voice.playbackRate = voice.playbackRate === 1 ? 1.5 : voice.playbackRate === 1.5 ? 2 : 1; event.currentTarget.textContent = fa(voice.playbackRate) + '×'; });
    document.addEventListener('click', event => {
        const button = event.target.closest('[data-audio-url]');
        if (!button) return;
        $('preview-audio')?.pause(); voice.pause(); voice.playbackRate = 1; $('voice-speed').textContent = '۱×';
        $('voice-error').textContent = ''; $('voice-time').textContent = '۰۰:۰۰'; $('voice-title').textContent = button.dataset.audioTitle || 'پیام صوتی بازدید';
        voice.src = button.dataset.audioUrl; voice.load(); dialog.showModal();
    });
    const panel = $('crm-recorder');
    if (!panel) return;
    const mic = $('record'), stop = $('stop'), lockButton = $('lock'), send = $('save'), file = $('audio-file');
    const preview = $('preview-audio'), draft = $('draft'), status = $('recorder-status');
    const csrf = panel.querySelector('[name=csrfmiddlewaretoken]').value;
    player(preview, $('preview-play'), $('preview-seek'));
    let recorder, stream, blob, blobUrl = '', savedUrl = '', audioUrl = '', visitStamp = '', pending = false, requesting = false;
    let holding = false, locked = false, originY = 0, timer, elapsed = 0, pointerId = null;
    const message = (text, error = false) => { status.textContent = text; status.classList.toggle('text-danger', error); };
    const recording = () => recorder?.state === 'recording';
    const cleanupMic = () => { stream?.getTracks().forEach(track => track.stop()); clearInterval(timer); };
    const refresh = () => {
        mic.disabled = pending; if (file) file.disabled = pending || requesting || recording();
        send.disabled = pending || requesting || recording() || !blob;
        stop.hidden = !recording(); lockButton.hidden = !recording();
        lockButton.querySelector('span').textContent = locked ? 'lock' : 'lock_open';
        mic.classList.toggle('is-recording', recording()); $('busy').hidden = !pending;
        panel.setAttribute('aria-busy', String(pending));
    };
    function discard() {
        preview.pause(); preview.removeAttribute('src'); preview.load();
        if (blobUrl) URL.revokeObjectURL(blobUrl);
        blob = null; blobUrl = ''; savedUrl = ''; audioUrl = ''; draft.hidden = true; if (file) file.value = ''; refresh();
    }
    function select(value) {
        discard();
        if (!value || !value.size || value.size > 10 * 1024 * 1024) { message('فایل خالی است یا از ۱۰ مگابایت بیشتر است.', true); return; }
        blob = value; blobUrl = URL.createObjectURL(blob); preview.src = blobUrl; draft.hidden = false;
        message('صدا آماده ارسال است.'); refresh();
    }
    function finish() { holding = false; locked = false; if (recording()) recorder.stop(); }
    function lockRecording() { if (!recording() && !requesting) return; locked = true; message('ضبط قفل شد؛ برای پایان دکمه پایان ضبط را بزنید.'); refresh(); }
    async function begin() {
        if (pending || requesting || recording()) return;
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) { message('ضبط در دسترس نیست؛ مجوز میکروفن و HTTPS را بررسی یا فایل صوتی انتخاب کنید.', true); return; }
        requesting = true; refresh();
        try {
            stream = await navigator.mediaDevices.getUserMedia({audio:true});
            if (!holding && !locked) { cleanupMic(); return; }
            discard(); preview.pause(); voice.pause();
            const mime = ['audio/webm;codecs=opus','audio/mp4','audio/ogg;codecs=opus'].find(value => MediaRecorder.isTypeSupported(value));
            recorder = new MediaRecorder(stream, mime ? {mimeType:mime,audioBitsPerSecond:64000} : {});
            const chunks = []; let bytes = 0, failed = false; elapsed = 0;
            recorder.addEventListener('dataavailable', event => { if (event.data.size) { chunks.push(event.data); bytes += event.data.size; } if (bytes > 10 * 1024 * 1024) finish(); });
            recorder.addEventListener('stop', () => { cleanupMic(); locked = false; if (!failed) select(new Blob(chunks, {type:recorder.mimeType})); refresh(); }, {once:true});
            recorder.addEventListener('error', () => { failed = true; cleanupMic(); locked = false; message('ضبط قطع شد؛ دوباره تلاش کنید.', true); refresh(); });
            recorder.start(1000); $('timer').textContent = '۰۰:۰۰'; message(locked ? 'ضبط قفل شده است.' : 'در حال ضبط؛ برای قفل به بالا بکشید.');
            timer = setInterval(() => { elapsed++; $('timer').textContent = time(elapsed); if (elapsed >= 300) finish(); },1000);
        } catch (_) { cleanupMic(); message('دسترسی میکروفن ممکن نشد؛ فایل صوتی انتخاب کنید.',true); }
        finally { requesting = false; refresh(); }
    }
    mic.addEventListener('pointerdown', event => {
        if (event.button !== 0 || pending || requesting || recording()) return;
        event.preventDefault(); pointerId = event.pointerId; originY = event.clientY; holding = true; locked = false;
        mic.setPointerCapture(event.pointerId); begin();
    });
    mic.addEventListener('pointermove', event => { if (event.pointerId === pointerId && holding && originY - event.clientY > 60) lockRecording(); });
    function release(event) { if (event.pointerId !== pointerId) return; holding = false; pointerId = null; if (!locked) finish(); }
    mic.addEventListener('pointerup', release); mic.addEventListener('pointercancel', release); mic.addEventListener('lostpointercapture', release);
    mic.addEventListener('keydown', event => { if ([' ','Enter'].includes(event.key)) { event.preventDefault(); if (!event.repeat) { if (recording()) finish(); else { holding = true; locked = true; begin(); } } } });
    mic.addEventListener('contextmenu', event => event.preventDefault());
    lockButton.addEventListener('click', lockRecording); stop.addEventListener('click', finish);
    $('discard').addEventListener('click', () => { if (!pending) { discard(); message('ضبط حذف شد.'); } });
    file?.addEventListener('change', () => select(file.files[0]));
    async function post(url, data) {
        const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 205000);
        try {
            const response = await fetch(url,{method:'POST',body:data,credentials:'same-origin',cache:'no-store',signal:controller.signal,headers:{'X-CSRFToken':csrf,Accept:'application/json'}});
            if (response.redirected) throw new Error('نشست شما پایان یافته است.');
            let result; try { result = await response.json(); } catch (_) { throw new Error('پاسخ سرور دریافت نشد؛ اتصال را بررسی کنید.'); }
            if (!response.ok) throw new Error(result.error || 'عملیات انجام نشد.');
            if (typeof result.summary !== 'undefined' && (typeof result.summary !== 'string' || !result.summary.trim())) throw new Error('خلاصه معتبر دریافت نشد.');
            return result;
        } finally { clearTimeout(timeout); }
    }
    function showSummary(row, summary, url) {
        row.replaceChildren();
        const button = document.createElement('button'); button.type = 'button'; button.className = 'crm-summary-button'; button.dataset.audioUrl = url;
        const text = document.createElement('span'); text.className = 'crm-chat-text'; text.textContent = summary;
        const hint = document.createElement('span'); hint.className = 'crm-chat-listen'; hint.textContent = '▶ شنیدن صدای اصلی';
        button.append(text,hint); row.append(button);
    }
    send.addEventListener('click', async () => {
        if (!blob || pending || recording()) return;
        pending = true; preview.pause(); refresh(); message('در حال ذخیره و آماده‌سازی خلاصه…');
        try {
            if (!savedUrl) { const form = new FormData(); form.append('audio',blob,'visit-audio'); const result = await post(panel.dataset.uploadUrl,form); savedUrl = result.transcribe_url; audioUrl = result.audio_url; visitStamp = [result.date, result.time].filter(Boolean).join(' · '); }
            const result = await post(savedUrl);
            const row = document.createElement('article'); row.className = 'crm-chat-message crm-chat-message--own'; showSummary(row,result.summary,audioUrl);
            const footer = document.createElement('footer'); footer.className = 'crm-chat-meta'; footer.textContent = fa(visitStamp); row.append(footer);

            $('empty-chat')?.remove(); $('chat-messages').append(row); row.scrollIntoView({behavior:'smooth',block:'center'});
            discard(); message('خلاصه گزارش ارسال شد.');
        } catch (error) { message(error.name === 'AbortError' ? 'پاسخ دیر شد؛ صدا را در تاریخچه بررسی و پردازش را دوباره امتحان کنید.' : error.message,true); }
        finally { pending = false; refresh(); }
    });
    document.querySelectorAll('[data-retry-url]').forEach(button => button.addEventListener('click', async () => {
        if (pending || recording() || requesting) return;
        pending = true; button.disabled = true; refresh(); message('در حال آماده‌سازی خلاصه…');
        try { const result = await post(button.dataset.retryUrl); const row = button.closest('[data-report-row]'); const url = row.querySelector('[data-audio-url]').dataset.audioUrl; const footer = row.querySelector('footer'); showSummary(row,result.summary,url); row.append(footer); message('خلاصه آماده شد.'); }
        catch (error) { message(error.name === 'AbortError' ? 'پاسخ دیر شد؛ دوباره تلاش کنید.' : error.message,true); button.disabled = false; }
        finally { pending = false; refresh(); }
    }));
    window.addEventListener('beforeunload', event => { if (pending || recording() || (blob && !savedUrl)) { event.preventDefault(); event.returnValue = ''; } });
    window.addEventListener('pagehide', () => { holding = false; locked = false; cleanupMic(); preview.pause(); voice.pause(); if (blobUrl) URL.revokeObjectURL(blobUrl); });
    refresh();
})();
