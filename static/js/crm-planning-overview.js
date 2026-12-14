(() => {
    'use strict';
    const visitor = document.getElementById('plan-visitor');
    visitor?.addEventListener('change', () => {
        if (visitor.value) visitor.form.requestSubmit();
    });
})();
