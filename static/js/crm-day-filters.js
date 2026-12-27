/* Filters only hide presentation: all draft inputs remain in the saved plan. */
(() => {
    const panel = document.querySelector('.day-filters');
    if (!panel) return;
    const statuses = new Set(), types = new Set();
    const apply = () => {
        const cards = [...document.querySelectorAll('[data-day-card]')];
        let visible = 0;
        cards.forEach(card => {
            const matches = (!statuses.size || statuses.has(card.dataset.status)) && (!types.size || types.has(card.dataset.potential));
            card.hidden = !matches;
            if (matches) visible++;
        });
        panel.querySelectorAll('[data-day-filter]').forEach(button => button.setAttribute('aria-pressed', String(statuses.has(button.dataset.dayFilter))));
        panel.querySelectorAll('[data-day-type]').forEach(button => button.setAttribute('aria-pressed', String(types.has(button.dataset.dayType))));
        panel.querySelector('[data-day-filter-count]').textContent = `${visible.toLocaleString('fa-IR')} از ${cards.length.toLocaleString('fa-IR')} مشتری`;
    };
    panel.addEventListener('click', event => {
        const button = event.target.closest('button'); if (!button) return;
        if (button.hasAttribute('data-day-clear')) {statuses.clear();types.clear();}
        else {const status = button.hasAttribute('data-day-filter'), set = status ? statuses : types, value = status ? button.dataset.dayFilter : button.dataset.dayType; set.has(value) ? set.delete(value) : set.add(value);}
        apply();
    });
    const list = document.getElementById('plan-cards');
    if (list) new MutationObserver(apply).observe(list, {childList:true});
    apply();
})();
