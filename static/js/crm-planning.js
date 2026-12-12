(() => {
    'use strict';
    const form = document.getElementById('plan-save');
    const list = document.getElementById('plan-cards');
    const editable = form?.dataset.editable === '1';
    const key = 'crm-plan:' + form?.dataset.draftKey;
    // Tab-local draft survives customer search/pagination; cleared on successful POST redirect.
    const storage = {get: () => {try {return JSON.parse(sessionStorage.getItem(key));} catch {return null;}},
        set: value => {try {sessionStorage.setItem(key, JSON.stringify(value));} catch {}},
        clear: () => {try {sessionStorage.removeItem(key);} catch {}}};
    const rows = () => Array.from(list?.querySelectorAll('.plan-customer') || []);
    const persist = () => storage.set({rows: rows().map(row => ({id:row.dataset.id, name:row.dataset.name})), time:Date.now()});
    const canonical = id => id.toLowerCase().replace(/[{}]/g, '');
    const add = (id, name) => {
        if (rows().some(row => canonical(row.dataset.id) === canonical(id))) return;
        document.getElementById('plan-empty')?.remove();
        const row = document.createElement('article'); row.className = 'plan-customer card border-0 rounded-4 p-3'; row.dataset.id = id; row.dataset.name = name;
        const input = document.createElement('input'); input.type = 'hidden'; input.name = 'customers'; input.value = id;
        const line = document.createElement('div'); line.className = 'd-flex justify-content-between align-items-center gap-2';
        const label = document.createElement('strong'); label.textContent = name;
        const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'btn btn-sm btn-outline-danger plan-remove'; remove.textContent = 'حذف'; remove.setAttribute('aria-label','حذف ' + name);
        line.append(label, remove); row.append(input, line); list.append(row);
    };
    if (editable) {
        if (new URLSearchParams(location.search).has('saved')) storage.clear();
        const draft = storage.get();
        if (draft && Date.now() - draft.time < 4 * 3600000 && Array.isArray(draft.rows)) {
            const selected = new Set(draft.rows.map(row => canonical(row.id)));
            rows().forEach(row => {if (!selected.has(canonical(row.dataset.id)) && row.dataset.completed !== '1') row.remove();});
            draft.rows.forEach(row => add(row.id, row.name));
        }
        document.querySelectorAll('.plan-add').forEach(button => button.addEventListener('click', () => {add(button.dataset.id, button.dataset.name); persist();}));
        list.addEventListener('click', event => {const button = event.target.closest('.plan-remove'); if (button) {button.closest('.plan-customer').remove(); persist();}});
        // Clear only when the server confirms success through its redirect URL marker.
        if (new URLSearchParams(location.search).has('saved')) storage.clear();
        document.getElementById('plan-reset').addEventListener('click', () => {storage.clear(); location.reload();});
        form.addEventListener('submit', () => {
            // One bounded JSON field avoids Django's 1000-field limit for bulk plans.
            const input = document.createElement('input'); input.type = 'hidden'; input.name = 'customers_json';
            input.value = JSON.stringify(rows().map(row => row.dataset.id));
            form.querySelectorAll('input[name="customers"]').forEach(field => {field.disabled = true;});
            form.append(input);
        });
        const bulk = document.getElementById('plan-area-add');
        bulk.addEventListener('click', async () => {
            const area = document.getElementById('plan-area').value;
            const feedback = document.getElementById('plan-feedback');
            if (!area) {feedback.textContent = 'منطقه را انتخاب کنید.'; return;}
            bulk.disabled = true;
            try {
                const response = await fetch(bulk.dataset.url + '?area=' + encodeURIComponent(area), {headers:{Accept:'application/json'}});
                if (!response.ok) throw new Error();
                const data = await response.json(); data.customers.forEach(c => add(c.gcustomerid, c.custname)); persist();
                feedback.textContent = 'مشتریان منطقه به فهرست اضافه شدند؛ برای ثبت نهایی ذخیره کنید.';
            } catch {feedback.textContent = 'دریافت مشتریان انجام نشد؛ دوباره تلاش کنید.';}
            finally {bulk.disabled = false;}
        });
    }
    document.querySelectorAll('.plan-summary-toggle').forEach(button => button.addEventListener('click', () => {
        const content = document.getElementById(button.getAttribute('aria-controls')); content.hidden = !content.hidden;
        button.setAttribute('aria-expanded', String(!content.hidden));
    }));
    document.querySelectorAll('.plan-customer').forEach(card => card.addEventListener('click', event => {
        if (event.target.closest('button, a, input')) return;
        card.querySelector('.plan-summary-toggle')?.click();
    }));
    const dialog = document.getElementById('plan-date-dialog');
    document.querySelectorAll('.plan-replan').forEach(button => button.addEventListener('click', () => {
        document.getElementById('replan-id').value = button.dataset.plan;
        document.getElementById('replan-name').textContent = button.dataset.name;
        document.getElementById('due-date').value = ''; dialog.showModal();
    }));
    document.getElementById('replan-close')?.addEventListener('click', () => dialog.close());
})();
