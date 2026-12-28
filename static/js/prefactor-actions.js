/* Nonvisitor approval and read-only warehouse posting. No writes on preview/cancel. */
document.addEventListener('DOMContentLoaded', () => {
    const root = document.getElementById('prefactorStockModal');
    if (!root) return;
    const modal = bootstrap.Modal.getOrCreateInstance(root), find = name => root.querySelector('[data-stock-'+name+']');
    const fa = value => String(value || '').replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
    let busy = false, endpoint = '', token = '';
    const post = async (url, action, signed='') => {
        const data = new FormData(); data.set('action',action); data.set('token',signed);
        data.set('csrfmiddlewaretoken',find('form').querySelector('[name=csrfmiddlewaretoken]').value);
        const response = await fetch(url,{method:'POST',body:data,headers:{Accept:'application/json'}});
        if (response.redirected) throw new Error('نشست منقضی شده است؛ دوباره وارد شوید.');
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || 'عملیات انجام نشد.');
        return result;
    };
    document.querySelectorAll('.js-prefactor-approve, .js-prefactor-disapprove').forEach(button => button.addEventListener('click',async () => {
        const disapprove = button.classList.contains('js-prefactor-disapprove');
        if (busy || !confirm(disapprove ? 'آیا از لغو تأیید این پیش فاکتور اطمینان دارید؟' : 'آیا از تأیید این پیش فاکتور اطمینان دارید؟')) return;
        busy = true; button.disabled = true;
        try {await post(button.dataset.url,disapprove ? 'disapprove' : 'approve'); location.reload();}
        catch(error) {alert(error.message || 'خطای ارتباط؛ پیش از تلاش مجدد فهرست را بررسی کنید.');}
        finally {busy = false; button.disabled = false;}
    }));
    document.querySelectorAll('.js-prefactor-stock').forEach(button => button.addEventListener('click',async () => {
        if (busy) return; busy = true; button.disabled = true;
        try {
            const response = await fetch(button.dataset.url,{headers:{Accept:'application/json'},cache:'no-store'});
            if (response.redirected) throw new Error('نشست منقضی شده است؛ دوباره وارد شوید.');
            const data = await response.json(); if (!response.ok) throw new Error(data.error || 'دریافت اطلاعات انجام نشد.');
            endpoint = button.dataset.url; token = data.token; find('error').textContent = '';
            find('number').textContent = 'پیش فاکتور ' + fa(data.number);
            ['customer','inventory','date','description'].forEach(name => find(name).textContent = fa(data[name]));
            find('items').replaceChildren();
            data.items.forEach((item,index) => {
                const row = document.createElement('div'); row.className = 'prefactor-stock-row';
                const number = document.createElement('span'); number.className = 'conversion-row-number'; number.textContent = fa(index+1);
                const content = document.createElement('div'), title = document.createElement('strong'), qty = document.createElement('p');
                title.className = 'small'; title.textContent = fa(item.name); qty.className = 'small text-secondary mb-0 mt-1'; qty.textContent = fa(item.quantity) + ' ' + item.unit;
                content.append(title,qty);row.append(number,content);find('items').append(row);
            }); modal.show();
        } catch(error) {alert(error.message || 'دریافت اطلاعات انجام نشد.');}
        finally {busy = false; button.disabled = false;}
    }));
    root.addEventListener('hide.bs.modal',event=>{if(busy) event.preventDefault();});
    root.addEventListener('hidden.bs.modal',()=>{endpoint='';token='';find('items').replaceChildren();});
    find('form').addEventListener('submit',async event=>{
        event.preventDefault();if(busy || !token) return;busy=true;find('error').textContent='';
        root.querySelectorAll('button').forEach(button=>button.disabled=true);
        try {await post(endpoint,'stock',token);location.reload();}
        catch(error) {find('error').textContent=(error.message || 'خطای ارتباط') + ' در صورت قطع ارتباط، پیش از تلاش مجدد فهرست را بررسی کنید.';}
        finally {busy=false;root.querySelectorAll('button').forEach(button=>button.disabled=false);}
    });
});
