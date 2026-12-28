/* Draft-only modal: aborting or dismissing never mutates the source document. */
document.addEventListener('DOMContentLoaded', () => {
    const root = document.getElementById('convertSaleRequestModal');
    if (!root) return;
    const modal = bootstrap.Modal.getOrCreateInstance(root);
    const el = name => document.getElementById('convert-sr-' + name);
    let draft = null, endpoint = '', busy = false, loading = false;
    const norm = value => String(value || '').toLowerCase();
    const ascii = value => String(value).replace(/[۰-۹٠-٩]/g, ch => String('۰۱۲۳۴۵۶۷۸۹'.includes(ch) ? '۰۱۲۳۴۵۶۷۸۹'.indexOf(ch) : '٠١٢٣٤٥٦٧٨٩'.indexOf(ch))).replace(/[٬,]/g,'').replace(/٫/g,'.');
    const persian = value => String(value).replace(/\d/g, digit => '۰۱۲۳۴۵۶۷۸۹'[digit]);
    const scaled = value => {
        const normalized = ascii(value || '0');
        if (!/^\d+(?:\.\d{0,8})?$/.test(normalized)) return 0n;
        const [integer, fraction=''] = normalized.split('.');
        return BigInt(integer)*100000000n + BigInt(fraction.padEnd(8,'0'));
    };
    const totalOf = items => items.reduce((sum, item) => sum + scaled(item.quantity)*scaled(item.price)/100000000n - scaled(item.discount) + scaled(item.othercost), 0n);
    const money = value => new Intl.NumberFormat('fa-IR').format((value + (value >= 0n ? 50000000n : -50000000n))/100000000n);
    const updateTotal = () => {
        const items = [...el('items').children].map(row => Object.fromEntries(['quantity','price','discount','othercost'].map(field => [field,row.querySelector('[data-'+field+']').value])));
        el('total').textContent = money(totalOf(items));
    };
    function choices(select, rows, id, label, value, optional=false) {
        select.replaceChildren(new Option(optional ? 'بدون ویزیتور' : 'انتخاب کنید…', ''));
        rows.forEach(row => select.add(new Option(persian(row[label]),row[id])));
        const match = [...select.options].find(option => norm(option.value) === norm(value));
        select.value = match ? match.value : '';
    }
    const renumber = () => [...el('items').children].forEach((row, index) => {row.querySelector('[data-row-number]').textContent = persian(index + 1);});
    function addItem(item={}) {
        const row = document.createElement('div'); row.className = 'line-item border rounded-3 p-3 bg-white';
        row.innerHTML = '<div class="d-flex align-items-center gap-2 mb-2"><span class="conversion-row-number" data-row-number></span><span class="small text-secondary">ردیف کالا</span></div><label class="d-block small">کالا<select class="form-select mb-2" data-product required></select></label><div class="row g-2"><label class="col-6 small">تعداد<input class="form-control line-item__input text-center" data-quantity type="number" min="0.00000001" max="999999999999.99999999" step="0.00000001" required></label><label class="col-6 small">فی واحد (ریال)<input class="form-control line-item__input bg-light text-start" data-price readonly dir="ltr"></label></div><div class="row g-2 mt-1"><label class="col-6 small">تخفیف (ریال)<input class="form-control" data-discount type="number" min="0" step="1" required></label><label class="col-6 small">هزینه دیگر (ریال)<input class="form-control" data-othercost type="number" min="0" step="1" required></label></div><label class="d-block small mt-2">توضیحات ردیف<input class="form-control" data-description maxlength="500"></label><button type="button" class="btn btn-sm text-danger mt-2 px-0 d-inline-flex align-items-center gap-1" data-remove><span class="material-symbols-outlined fs-6" aria-hidden="true">delete</span>حذف کالا</button>';
        const product = row.querySelector('[data-product]');
        choices(product, draft.products, 'id','name',item.id);
        row.querySelector('[data-quantity]').value = item.quantity || '1';
        row.querySelector('[data-description]').value = item.description || '';
        ['discount','othercost'].forEach(field => row.querySelector('[data-'+field+']').value = item[field] || '0');
        const updatePrice = () => {
            const original = draft.items.find(i => norm(i.id) === norm(product.value));
            const selected = draft.products.find(p => norm(p.id) === norm(product.value));
            row.querySelector('[data-price]').value = persian(original ? original.price : (selected ? selected.price : ''));
            updateTotal();
        };
        product.addEventListener('change',updatePrice); updatePrice();
        row.querySelector('[data-remove]').addEventListener('click',()=>{row.remove();renumber();updateTotal();});
        row.querySelectorAll('[data-quantity],[data-discount],[data-othercost]').forEach(input => {
            input.type = 'text'; input.inputMode = input.hasAttribute('data-quantity') ? 'decimal' : 'numeric';
            input.pattern = input.hasAttribute('data-quantity') ? '[0-9۰-۹٠-٩]+([.٫][0-9۰-۹٠-٩]{1,8})?' : '[0-9۰-۹٠-٩]+';
            input.value = persian(input.value);
            input.addEventListener('input', () => { const start=input.selectionStart; input.value=persian(input.value); input.setSelectionRange(start,start); updateTotal(); });
        });
        el('items').append(row); renumber(); updateTotal();
    }
    document.querySelectorAll('.js-convert-sr').forEach(button => button.addEventListener('click', async () => {
        if (loading || busy || !window.confirm('آیا از تبدیل این درخواست فروش به پیش فاکتور اطمینان دارید؟')) return;
        loading = true; button.disabled = true;
        try {
            const response = await fetch(button.dataset.url, {headers:{Accept:'application/json'},cache:'no-store'});
            if (response.redirected) throw new Error('نشست منقضی شده است؛ دوباره وارد شوید.');
            const data = await response.json(); if (!response.ok) throw new Error(data.error || 'خطا در دریافت درخواست');
            draft = data; endpoint = button.dataset.url; el('error').textContent = '';
            el('source').textContent = persian(`درخواست ${data.number} — ${data.date}`);
            el('customer').value = data.customer;
            choices(el('branch'),data.branches,'gbranchid','branchname',data.branch);
            choices(el('inventory'),data.inventories,'ginvid','invname',data.inventory);
            choices(el('visitor'),data.visitors,'id','name',data.visitor,true);
            el('description').value = data.descriptions; el('items').replaceChildren();
            el('original-total').textContent = money(totalOf(data.items));
            data.items.forEach(addItem); updateTotal(); modal.show();
        } catch (error) { window.alert(error.message || 'خطا در دریافت اطلاعات'); }
        finally { loading = false; button.disabled = false; }
    }));
    el('add').addEventListener('click',()=>{if(draft && !busy) addItem();});
    root.addEventListener('hide.bs.modal',event=>{if(busy) event.preventDefault();});
    root.addEventListener('hidden.bs.modal',()=>{draft=null; endpoint=''; el('items').replaceChildren();});
    el('form').addEventListener('submit',async event=>{
        event.preventDefault(); if(busy || !draft) return;
        const items = [...el('items').children].map(row=>({id:row.querySelector('[data-product]').value,quantity:ascii(row.querySelector('[data-quantity]').value),description:row.querySelector('[data-description]').value,discount:ascii(row.querySelector('[data-discount]').value),othercost:ascii(row.querySelector('[data-othercost]').value)}));
        if(!items.length) {el('error').textContent='حداقل یک کالا لازم است.';return;}
        busy = true; el('error').textContent='';
        root.querySelectorAll('button,input,select,textarea').forEach(control=>control.disabled=true);
        try {
            const response = await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':el('form').querySelector('[name=csrfmiddlewaretoken]').value},body:JSON.stringify({token:draft.token,branch:el('branch').value,inventory:el('inventory').value,visitor:el('visitor').value,descriptions:el('description').value,items})});
            if(response.redirected) throw new Error('نشست منقضی شده است؛ دوباره وارد شوید.');
            const result = await response.json(); if(!response.ok) throw new Error(result.error || 'خطا در ثبت پیش فاکتور');
            window.location.reload();
        } catch(error) {el('error').textContent=(error.message || 'خطای ارتباط') + ' در صورت قطع ارتباط، پیش از تلاش مجدد فهرست را بررسی کنید.';}
        finally {busy=false;root.querySelectorAll('button,input,select,textarea').forEach(control=>control.disabled=false);}
    });
});
