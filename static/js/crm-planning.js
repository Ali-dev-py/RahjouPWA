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
    const persist = () => storage.set({rows: rows().map(row => ({id:row.dataset.id, name:row.dataset.name, mobile:row.dataset.mobile, area:row.dataset.area, last_visit:row.dataset.lastVisit, potential:row.dataset.potential === '1'})), time:Date.now()});
    const canonical = id => id.toLowerCase().replace(/[{}]/g, '');
    const add = (id, name, metadata = {}) => {
        if (rows().some(row => canonical(row.dataset.id) === canonical(id))) return;
        document.getElementById('plan-empty')?.remove();
        const row = document.createElement('article'); row.className = 'plan-customer card crm-plan-customer'; row.classList.add('day-customer-card'); row.setAttribute('data-day-card',''); row.dataset.status = 'pending'; row.dataset.id = id; row.dataset.name = name; row.dataset.mobile = metadata.mobile || ''; row.dataset.area = metadata.area || ''; row.dataset.lastVisit = metadata.last_visit || ''; row.dataset.potential = metadata.potential ? '1' : '0';
        const input = document.createElement('input'); input.type = 'hidden'; input.name = 'customers'; input.value = id;
        const line = document.createElement('div'); line.className = 'plan-customer-main crm-customer-row';
        const avatar = document.createElement('span'); avatar.className = 'crm-avatar material-symbols-outlined day-status-icon day-status-icon--pending'; avatar.textContent = 'schedule'; avatar.setAttribute('role', 'img'); avatar.setAttribute('aria-label', 'در انتظار');
        const label = document.createElement('strong'); label.textContent = name; label.className = 'd-block';
        const identity = document.createElement('span'); identity.className = 'crm-customer-identity flex-grow-1 min-width-0'; identity.append(label);
        if (metadata.potential) {const badge = document.createElement('span'); badge.className = 'crm-prospect-badge'; badge.textContent = 'بالقوه'; label.append(' ', badge);}
        const fa = value => String(value).replace(/[0-9]/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
        const tags = document.createElement('span'); tags.className = 'crm-customer-tags';
        for (const [value, cls, prefix] of [[metadata.area, 'crm-area-tag', ''], [metadata.last_visit, 'crm-visit-tag', 'آخرین بازدید ']]) {
            if (!value) continue; const tag = document.createElement('span'); tag.className = cls; tag.textContent = prefix + fa(value); if (cls === 'crm-area-tag') label.append(' ', tag); else tags.append(tag);
        }
        identity.append(tags);
        const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'btn btn-sm btn-outline-danger plan-remove'; const trash = document.createElement('span'); trash.className = 'material-symbols-outlined'; trash.textContent = 'delete'; trash.setAttribute('aria-hidden', 'true'); remove.append(trash); remove.setAttribute('aria-label','حذف ' + name);
        line.append(avatar, identity, remove); row.append(input, line); list.append(row);
    };
    if (new URLSearchParams(location.search).has('saved')) storage.clear();
    if (editable) {
        const draft = storage.get();
        if (draft && Date.now() - draft.time < 4 * 3600000 && Array.isArray(draft.rows)) {
            const selected = new Set(draft.rows.map(row => canonical(row.id)));
            rows().forEach(row => {if (!selected.has(canonical(row.dataset.id)) && row.dataset.completed !== '1') row.remove();});
            draft.rows.forEach(row => add(row.id, row.name, row));
        }
        document.querySelectorAll('.plan-add').forEach(button => button.addEventListener('click', () => {add(button.dataset.id, button.dataset.name, {mobile:button.dataset.mobile, area:button.dataset.area, last_visit:button.dataset.lastVisit, potential:button.dataset.potential === '1'}); persist();}));
        list.addEventListener('click', event => {const button = event.target.closest('.plan-remove'); if (button) {button.closest('.plan-customer').remove(); persist();}});
        // Clear only when the server confirms success through its redirect URL marker.
        if (new URLSearchParams(location.search).has('saved')) storage.clear();
        document.getElementById('plan-reset').addEventListener('click', event => {
            storage.clear();
            if (event.currentTarget.tagName !== 'A') location.reload();
        });
        form.addEventListener('submit', () => {
            // One bounded JSON field avoids Django's 1000-field limit for bulk plans.
            const input = document.createElement('input'); input.type = 'hidden'; input.name = 'customers_json';
            input.value = JSON.stringify(rows().map(row => row.dataset.id));
            form.querySelectorAll('input[name="customers"]').forEach(field => {field.disabled = true;});
            form.append(input);
        });
        const areaSelect = document.getElementById('plan-area');
        // Keep the native control as a fallback; enhance it with accessible toggle rows.
        const areaList = document.createElement('div');
        areaList.className = 'plan-area-list';
        areaList.setAttribute('role','group');
        areaList.setAttribute('aria-label','انتخاب مناطق جغرافیایی');
        const areaButtons = Array.from(areaSelect.options, option => {
            const button = document.createElement('button');
            button.type = 'button'; button.className = 'plan-area-option';
            button.setAttribute('aria-pressed',String(option.selected));
            const icon = document.createElement('span'); icon.className = 'material-symbols-outlined'; icon.setAttribute('aria-hidden','true');
            const name = document.createElement('span'); name.textContent = option.textContent;
            button.append(icon,name);
            button.addEventListener('click', () => {
                if (areaSelect.disabled) return;
                option.selected = !option.selected;
                areaSelect.dispatchEvent(new Event('change',{bubbles:true}));
            });
            areaList.append(button);
            return {button,option,icon};
        });
        const syncAreas = () => areaButtons.forEach(({button,option,icon}) => {
            button.setAttribute('aria-pressed',String(option.selected));
            button.disabled = areaSelect.disabled;
            icon.textContent = option.selected ? 'check_circle' : 'radio_button_unchecked';
        });
        areaSelect.after(areaList); areaSelect.hidden = true; syncAreas();
        const loadArea = async () => {
            const areas = Array.from(areaSelect.selectedOptions, option => option.value);
            const feedback = document.getElementById('plan-feedback');
            syncAreas();
            if (!areas.length) {feedback.textContent = ''; return;}
            areaSelect.disabled = true; syncAreas();
            const save = form.querySelector('button[type="submit"]');
            save.disabled = true;
            feedback.textContent = 'در حال دریافت مشتریان منطقه…';
            try {
                const params = new URLSearchParams({visitor:areaSelect.dataset.visitor});
                areas.forEach(area => params.append('area',area));
                const response = await fetch(areaSelect.dataset.url + '?' + params.toString(), {headers:{Accept:'application/json'}});
                const data = await response.json();
                if (!response.ok) throw new Error(data.error || 'دریافت مشتریان انجام نشد؛ دوباره تلاش کنید.');
                const ids = new Set(rows().map(row => canonical(row.dataset.id)));
                data.customers.forEach(c => ids.add(canonical(c.gcustomerid)));
                if (ids.size > 5000) throw new Error('حداکثر ۵۰۰۰ مشتری در یک روز قابل ثبت است.');
                data.customers.forEach(c => add(c.gcustomerid, c.custname, c)); persist();
                feedback.textContent = data.customers.length
                    ? ''
                    : 'در این منطقه مشتری فعالی یافت نشد.';
            } catch (error) {feedback.textContent = error.message || 'دریافت مشتریان انجام نشد؛ دوباره تلاش کنید.';}
            finally {areaSelect.disabled = false; syncAreas(); save.disabled = false;}
        };
        areaSelect.addEventListener('change', loadArea);
    }
    document.querySelectorAll('.plan-summary-toggle').forEach(button => button.addEventListener('click', () => {
        const content = document.getElementById(button.getAttribute('aria-controls')); content.hidden = !content.hidden;
        button.setAttribute('aria-expanded', String(!content.hidden));
    }));
    document.querySelectorAll('.plan-customer').forEach(card => card.addEventListener('click', event => {
        if (event.target.closest('button, a, input')) return;
        if (card.dataset.customerUrl) location.assign(card.dataset.customerUrl);
    }));
    const dialog = document.getElementById('plan-date-dialog');
    document.querySelectorAll('.plan-replan').forEach(button => button.addEventListener('click', () => {
        document.getElementById('replan-id').value = button.dataset.plan || '';
        document.getElementById('replan-customer').value = button.dataset.customer || '';
        document.getElementById('replan-name').textContent = button.dataset.name;
        document.getElementById('due-date').value = ''; document.getElementById('replan-error').textContent = ''; dialog.showModal();
    }));
    let replanning = false;
    dialog?.addEventListener('cancel', event => { if (replanning) event.preventDefault(); });
    dialog?.querySelector('form').addEventListener('submit', async event => {
        event.preventDefault();
        if (replanning) return;
        const replanForm = event.currentTarget, error = document.getElementById('replan-error');
        const data = new FormData(replanForm);
        error.textContent = ''; replanning = true;
        replanForm.querySelectorAll('button').forEach(button => button.disabled = true);
        try {
            const response = await fetch(location.pathname, {method:'POST',body:data,headers:{Accept:'application/json'}});
            if (response.redirected) throw new Error('نشست منقضی شده است؛ دوباره وارد شوید.');
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'ثبت برنامه انجام نشد.');
            location.assign(result.url);
        } catch (err) {
            error.textContent = err.message || 'خطای ارتباط؛ دوباره تلاش کنید.'; error.focus();
        } finally {
            replanning = false; replanForm.querySelectorAll('button').forEach(button => button.disabled = false);
        }
    });
    document.getElementById('replan-close')?.addEventListener('click', () => dialog.close());
})();
