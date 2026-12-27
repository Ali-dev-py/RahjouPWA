/* Local Jalali month navigation: selecting a day never submits the form. */
(() => {
    'use strict';
    const calendar = document.querySelector('.dues-calendar');
    if (!calendar) return;
    const input = document.getElementById('due-date');
    const grid = calendar.querySelector('[data-calendar-grid]');
    const title = calendar.querySelector('[data-calendar-title]');
    const fa = value => String(value).replace(/[0-9]/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
    const latin = value => value.replace(/[۰-۹٠-٩]/g, d => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d) >= 0 ? '۰۱۲۳۴۵۶۷۸۹'.indexOf(d) : '٠١٢٣٤٥٦٧٨٩'.indexOf(d)));
    const formatter = new Intl.DateTimeFormat('en-US-u-ca-persian', {year:'numeric', month:'numeric', day:'numeric', timeZone:'UTC'});
    const parts = date => Object.fromEntries(formatter.formatToParts(date).filter(p => ['year','month','day'].includes(p.type)).map(p => [p.type, Number(p.value)]));
    const shift = (date, days) => new Date(date.getTime() + days * 86400000);
    const key = date => { const p = parts(date); return `${p.year}/${String(p.month).padStart(2,'0')}/${String(p.day).padStart(2,'0')}`; };
    let cursor = new Date(calendar.dataset.gregorian + 'T12:00:00Z');
    const first = date => shift(date, 1 - parts(date).day);
    const render = () => {
        cursor = first(cursor);
        const month = parts(cursor);
        title.textContent = fa(`${month.year}/${String(month.month).padStart(2,'0')}`);
        grid.replaceChildren();
        ['ش','ی','د','س','چ','پ','ج'].forEach(day => { const el = document.createElement('span'); el.textContent = day; grid.append(el); });
        for (let i = 0; i < (cursor.getUTCDay() + 1) % 7; i++) grid.append(document.createElement('span'));
        for (let day = cursor; parts(day).month === month.month; day = shift(day, 1)) {
            const value = key(day);
            const button = document.createElement('button');
            button.type = 'button';
            const reasons = [];
            if (calendar.dataset.noFriday === '1' && day.getUTCDay() === 5) reasons.push('جمعه: برنامه‌ریزی مجاز نیست');
            if (calendar.dataset.minGregorian && day < new Date(calendar.dataset.minGregorian + 'T00:00:00Z')) reasons.push('پیش از اولین تاریخ مجاز');
            button.disabled = reasons.length > 0;
            if (button.disabled) button.title = reasons.join(' · ');
            const selected = latin(input.value) === value;
            button.className = 'btn btn-sm ' + (selected ? 'btn-primary' : 'btn-light');
            button.setAttribute('aria-pressed', String(selected));
            button.setAttribute('aria-label', fa(value) + (reasons.length ? ' — ' + reasons.join(' · ') : ''));
            button.setAttribute('aria-disabled', String(button.disabled));
            button.textContent = fa(parts(day).day);
            button.addEventListener('click', () => {
                if (button.disabled) return;
                input.value = fa(value);
                input.dispatchEvent(new Event('change', {bubbles:true}));
                calendar.open = false;
                render();
                input.focus();
            });
            grid.append(button);
        }
    };
    calendar.querySelector('[data-calendar-prev]').addEventListener('click', () => { cursor = first(shift(first(cursor), -1)); render(); });
    calendar.querySelector('[data-calendar-next]').addEventListener('click', () => { cursor = first(shift(first(cursor), 32)); render(); });
    input.addEventListener('input', () => { input.value = fa(latin(input.value)); });
    calendar.addEventListener('toggle', () => {
        if (!calendar.open) return;
        // Align the calendar with a manually typed date without a server request.
        const wanted = latin(input.value);
        const year = Number(wanted.split('/')[0]);
        if (year >= 1200 && year <= 1700) {
            const anchor = new Date(Date.UTC(year + 621, 2, 20, 12));
            for (let i = -2; i <= 367; i++) {
                const candidate = shift(anchor, i);
                if (key(candidate) === wanted) { cursor = first(candidate); break; }
            }
        }
        render();
    });
    render();
})();
