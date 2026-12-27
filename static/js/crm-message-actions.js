/* Management actions are available to all nonvisitor users, not just authors. */
(() => {
    document.querySelectorAll('[data-message-actions]').forEach(panel => {
        let busy = false;
        panel.querySelectorAll('form').forEach(form => form.addEventListener('submit', async event => {
            event.preventDefault();
            if (busy) return;
            const deleting = form.hasAttribute('data-delete-message');
            if (deleting && !window.confirm('آیا از حذف این پیام اطمینان دارید؟')) return;
            const data = new FormData(form); data.set('action', deleting ? 'delete' : 'edit');
            busy = true;
            panel.querySelectorAll('button').forEach(button => button.disabled = true);
            const status = panel.querySelector('[data-message-error]'); status.textContent = '';
            try {
                const response = await fetch(panel.dataset.url, {method:'POST', body:data});
                if (response.redirected) throw new Error('نشست منقضی شده است؛ دوباره وارد شوید.');
                const result = await response.json();
                if (!response.ok) throw new Error(result.error || 'ذخیره انجام نشد.');
                window.location.reload();
            } catch(error) { status.textContent = error.message || 'خطای ارتباط؛ فهرست پیام‌ها را بررسی کنید.'; }
            finally { busy = false; panel.querySelectorAll('button').forEach(button => button.disabled = false); }
        }));
    });
})();
