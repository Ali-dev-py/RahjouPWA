/* Management text/audio messages: no transcription; private authenticated upload. */
(() => {
    'use strict';
    const panel = document.querySelector('[data-manager-chat]');
    if (!panel) return;
    const find = name => panel.querySelector(`[data-${name}]`);
    const form = find('message-form'), status = find('manager-status'), record = find('manager-record');
    const preview = find('manager-preview'), send = find('manager-send-audio'), discard = find('manager-discard');
    let recorder, stream, blob, url, busy = false, requesting = false, limitTimer;
    const stopTracks = () => {stream?.getTracks().forEach(t => t.stop()); stream = null; clearTimeout(limitTimer);};
    const active = () => recorder?.state === 'recording';
    const refresh = () => {
        record.disabled = busy || requesting;
        form.querySelector('button[type=submit]').disabled = busy || requesting || active();
        find('manager-file').disabled = busy || requesting || active();
        send.disabled = busy || !blob || active() || requesting;
        discard.disabled = busy || active();
    };
    const reset = () => {preview.pause(); preview.removeAttribute('src'); preview.load(); if (url) URL.revokeObjectURL(url); url = null; blob = null; preview.hidden = true; discard.hidden = true; refresh();};
    const draft = value => {reset(); if (!value.size || value.size > 10*1024*1024) {status.textContent = 'حداکثر حجم صدا ۱۰ مگابایت است.'; return;} blob = value; url = URL.createObjectURL(value); preview.src = url; preview.hidden = false; discard.hidden = false; refresh();};
    discard.addEventListener('click',reset);
    record.addEventListener('click',async () => {
        if (active()) {recorder.stop(); return;}
        if (busy || requesting) return;
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {status.textContent = 'ضبط صدا در این مرورگر در دسترس نیست؛ فایل صوتی انتخاب کنید.'; return;}
        requesting = true; refresh();
        try {
            stream = await navigator.mediaDevices.getUserMedia({audio:true});
            const chunks = []; let bytes = 0, oversized = false;
            recorder = new MediaRecorder(stream);
            recorder.addEventListener('dataavailable',event => {bytes += event.data.size; if (bytes > 10*1024*1024) {oversized = true; if (active()) recorder.stop();} else if (event.data.size) chunks.push(event.data);});
            recorder.addEventListener('stop',() => {stopTracks(); record.textContent = 'ضبط صدا'; record.setAttribute('aria-pressed','false'); if (!oversized) draft(new Blob(chunks,{type:recorder.mimeType})); else status.textContent = 'حجم ضبط بیش از حد مجاز است.'; refresh();});
            recorder.addEventListener('error',() => {stopTracks(); status.textContent = 'ضبط انجام نشد؛ دوباره تلاش کنید.';});
            recorder.start(1000); limitTimer = setTimeout(() => {if (active()) recorder.stop();}, 10*60*1000);
            record.textContent = 'پایان ضبط'; record.setAttribute('aria-pressed','true'); status.textContent = '';
        } catch {stopTracks(); status.textContent = 'دسترسی به میکروفن ممکن نشد.';}
        finally {requesting = false; refresh();}
    });
    find('manager-file').addEventListener('change',event => {if (event.target.files[0]) draft(event.target.files[0]); event.target.value = '';});
    const upload = async data => {
        if (busy || active() || requesting) return;
        busy = true; refresh(); status.textContent = 'در حال ارسال…';
        try {
            const response = await fetch(panel.dataset.url,{method:'POST',body:data,credentials:'same-origin',headers:{'X-CSRFToken':form.querySelector('[name=csrfmiddlewaretoken]').value,Accept:'application/json'}});
            if (response.redirected) throw new Error('نشست پایان یافته است؛ صفحه را تازه کنید.');
            const result = await response.json(); if (!response.ok) throw new Error(result.error || 'ارسال انجام نشد.');
            const destination = new URL(location.href); destination.searchParams.delete('page'); location.assign(destination.href);
        } catch(error) {status.textContent = error.message || 'ارسال انجام نشد؛ تاریخچه را پیش از تلاش مجدد بررسی کنید.';}
        finally {busy = false; refresh();}
    };
    form.addEventListener('submit',event => {event.preventDefault(); const text = form.elements.text.value.trim(); if (!text) return; const data = new FormData(); data.append('text',text); upload(data);});
    send.addEventListener('click',() => {if (!blob) return; const data = new FormData(); data.append('audio',blob,'message-audio'); upload(data);});
    window.addEventListener('pagehide',() => {if (active()) recorder.stop(); stopTracks(); if (url) URL.revokeObjectURL(url);});
})();
