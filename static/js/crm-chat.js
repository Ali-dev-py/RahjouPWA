/* Compact management messenger: text or original voice, one send action. */
(() => {
    'use strict';
    const panel = document.querySelector('[data-manager-chat]');
    if (!panel) return;
    const find = name => panel.querySelector(`[data-${name}]`);
    const form = find('message-form'), status = find('manager-status'), record = find('manager-record');
    const preview = find('manager-preview'), send = find('manager-send'), discard = find('manager-discard');
    const text = form.elements.text, audioDraft = find('manager-audio-draft');
    let recorder, stream, blob, url, busy = false, requesting = false, limitTimer, disposed = false;
    const stopTracks = () => {stream?.getTracks().forEach(t => t.stop()); stream = null; clearTimeout(limitTimer);};
    const active = () => recorder?.state === 'recording';
    const refresh = () => {
        const recording = active();
        record.disabled = busy || requesting || !!blob;
        record.classList.toggle('is-recording', recording);
        record.setAttribute('aria-pressed', String(recording));
        record.setAttribute('aria-label',recording ? 'پایان ضبط' : 'ضبط صدا');
        record.querySelector('span').textContent = recording ? 'stop' : 'mic';
        text.disabled = busy || requesting || recording || !!blob;
        text.hidden = !!blob;
        send.disabled = busy || requesting || recording || !(blob || text.value.trim());
        send.classList.toggle('is-sending',busy);
        discard.disabled = busy;
    };
    const resize = () => {text.style.height = 'auto'; text.style.height = Math.min(120, text.scrollHeight) + 'px'; refresh();};
    text.addEventListener('input',resize);
    text.addEventListener('keydown',event => {if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {event.preventDefault(); if (!send.disabled) form.requestSubmit();}});
    const reset = () => {preview.pause(); preview.removeAttribute('src'); preview.load(); if (url) URL.revokeObjectURL(url); url = null; blob = null; audioDraft.hidden = true; refresh();};
    const draft = value => {reset(); if (!value.size || value.size > 10*1024*1024) {status.textContent = 'حداکثر حجم صدا ۱۰ مگابایت است.'; return;} blob = value; url = URL.createObjectURL(value); preview.src = url; audioDraft.hidden = false; status.textContent = ''; refresh();};
    discard.addEventListener('click',reset);
    record.addEventListener('click',async () => {
        if (active()) {recorder.stop(); return;}
        if (busy || requesting || blob) return;
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {status.textContent = 'ضبط صدا در این مرورگر در دسترس نیست.'; return;}
        requesting = true; refresh();
        try {
            stream = await navigator.mediaDevices.getUserMedia({audio:true});
            if (disposed) {stopTracks(); return;}
            const chunks = []; let bytes = 0, oversized = false;
            recorder = new MediaRecorder(stream);
            recorder.addEventListener('dataavailable',event => {bytes += event.data.size; if (bytes > 10*1024*1024) {oversized = true; if (active()) recorder.stop();} else if (event.data.size) chunks.push(event.data);});
            recorder.addEventListener('stop',() => {stopTracks(); if (disposed) return; if (!oversized) draft(new Blob(chunks,{type:recorder.mimeType})); else {status.textContent = 'حجم ضبط بیش از حد مجاز است.'; refresh();}});
            recorder.addEventListener('error',() => {stopTracks(); status.textContent = 'ضبط انجام نشد؛ دوباره تلاش کنید.'; refresh();});
            recorder.start(1000); limitTimer = setTimeout(() => {if (active()) recorder.stop();},10*60*1000);
            status.textContent = 'در حال ضبط…';
        } catch {stopTracks(); status.textContent = 'دسترسی به میکروفن ممکن نشد.';}
        finally {requesting = false; refresh();}
    });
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
    form.addEventListener('submit',event => {event.preventDefault(); if (send.disabled) return; const data = new FormData(); if (blob) data.append('audio',blob,'message-audio'); else data.append('text',text.value.trim()); upload(data);});
    window.addEventListener('pagehide',() => {disposed = true; if (active()) recorder.stop(); stopTracks(); if (url) URL.revokeObjectURL(url);});
    resize();
})();
