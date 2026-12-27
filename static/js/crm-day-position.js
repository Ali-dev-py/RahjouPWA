/* Keep position separately per visitor/day, including edit/search/POST round trips. */
(() => {
    document.querySelectorAll('[data-confirm-delete]').forEach(form => form.addEventListener('submit', event => {
        if (!window.confirm('آیا از حذف این یادداشت اطمینان دارید؟')) event.preventDefault();
    }));
    const context = document.getElementById('plan-save');
    if (!context) return;
    const key = 'crm-day-scroll:' + context.dataset.draftKey;
    let restoring = true, timer;
    const save = () => { if (!restoring) { try { sessionStorage.setItem(key, String(window.scrollY)); } catch (_) {} } };
    const restore = () => {
        let y; try { y = Number(sessionStorage.getItem(key)); } catch (_) { restoring = false; return; }
        if (Number.isFinite(y) && y >= 0 && !location.hash) window.scrollTo(0, y);
        restoring = false;
    };
    window.addEventListener('scroll', () => { clearTimeout(timer); timer = setTimeout(save, 100); }, {passive:true});
    window.addEventListener('pagehide', save);
    document.addEventListener('submit', save, true);
    window.addEventListener('pageshow', event => { if (event.persisted) { restoring = false; return; } requestAnimationFrame(() => requestAnimationFrame(restore)); });
})();
