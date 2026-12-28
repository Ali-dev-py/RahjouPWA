/* Invoice preview is read-only except due days and originally zero-priced lines. */
document.addEventListener('DOMContentLoaded', () => {
    const root=document.getElementById('factorCreateModal'); if(!root) return;
    const find=name=>root.querySelector('[data-factor-'+name+']'), form=document.getElementById('factor-create-form'), order=document.getElementById('factor-order');
    const ascii=value=>String(value).replace(/[۰-۹٠-٩]/g,d=>String('۰۱۲۳۴۵۶۷۸۹'.includes(d)?'۰۱۲۳۴۵۶۷۸۹'.indexOf(d):'٠١٢٣٤٥٦٧٨٩'.indexOf(d))).replace(/٫/g,'.');
    const fa=value=>String(value ?? '').replace(/\d/g,d=>'۰۱۲۳۴۵۶۷۸۹'[d]);
    let preview=null,busy=false,requestId=0;
    const scale=(value,places)=>{const raw=ascii(value||'0');if(!/^\d+(?:\.\d+)?$/.test(raw))return 0n;const [i,f='']=raw.split('.');return BigInt(i)*10n**BigInt(places)+BigInt(f.slice(0,places).padEnd(places,'0'));};
    const divisor=100000000000000n;
    const money=net=>new Intl.NumberFormat('fa-IR').format((net+(net>=0n?divisor/2n:-divisor/2n))/divisor);
    const json=async response=>{if(response.redirected)throw Error('نشست منقضی شده است؛ دوباره وارد شوید.');let result;try{result=await response.json();}catch(_){throw Error('ارتباط با سرور برقرار نشد.');}if(!response.ok)throw Error(result.error||'اطلاعات در دسترس نیست؛ فهرست را تازه کنید.');return result;};
    const clear=()=>{preview=null;find('items').replaceChildren();find('info').hidden=true;find('total').textContent='—';find('submit').disabled=true;};
    const totals=()=>{let sum=0n;root.querySelectorAll('[data-factor-row]').forEach(row=>{const item=preview.items[Number(row.dataset.factorRow)];const price=row.querySelector('input')?.value??item.price;const net=scale(item.quantity,8)*scale(price,6)+(scale(item.othercost,6)-scale(item.discount,6))*100000000n;row.querySelector('[data-line-total]').textContent=money(net);sum+=net;});find('total').textContent=money(sum);};
    root.addEventListener('show.bs.modal',async()=>{
        if(busy)return;clear();find('error').textContent='';order.replaceChildren(new Option('در حال دریافت…',''));order.disabled=true;
        const id=++requestId;
        try{const data=await json(await fetch(root.dataset.url,{headers:{Accept:'application/json'},cache:'no-store'}));if(id!==requestId)return;order.replaceChildren(new Option(data.orders.length?'انتخاب کنید…':'حواله‌ای موجود نیست',''));data.orders.forEach(item=>order.add(new Option(fa(`${item.number} — ${item.date}`),item.id)));}
        catch(error){if(id===requestId)find('error').textContent=error.message;}finally{if(id===requestId)order.disabled=false;}
    });
    order.addEventListener('change',async()=>{
        clear();find('error').textContent='';const id=++requestId;if(!order.value)return;
        try{const data=await json(await fetch(root.dataset.url+'?order='+encodeURIComponent(order.value),{headers:{Accept:'application/json'},cache:'no-store'}));if(id!==requestId)return;preview=data;
            find('info').hidden=false;find('customer').textContent=fa(data.customer);find('source').textContent=fa(`پیش فاکتور ${data.prefactor} مورخ ${data.prefactor_date || data.date} · تاریخ فاکتور ${data.date} · ${data.inventory}`);find('description').textContent=[data.branch,data.visitors,data.description].filter(Boolean).join(' · ');
            data.items.forEach((item,index)=>{const row=document.createElement('div');row.className='factor-create-item';row.dataset.factorRow=index;const title=document.createElement('strong');title.className='small d-block mb-2';title.textContent=fa(`${index+1}. ${item.name}`);row.append(title);
                const qty=document.createElement('p');qty.className='small text-secondary';qty.textContent=fa(`تعداد: ${item.quantity} · تخفیف: ${item.discount} · هزینه دیگر: ${item.othercost}`);row.append(qty);
                if(item.description){const description=document.createElement('p');description.className='small text-secondary';description.textContent=item.description;row.append(description);}
                const label=document.createElement('label');label.className='small d-block';label.append('فی واحد (ریال): ');
                if(scale(item.price,6)===0n){const input=document.createElement('input');input.className='form-control mt-1';input.inputMode='decimal';input.pattern='[0-9۰-۹٠-٩]+([.٫][0-9۰-۹٠-٩]{1,6})?';input.value='۰';input.required=true;input.dataset.priceId=item.id;input.addEventListener('input',totals);label.append(input);}else{label.append(fa(item.price));}row.append(label);
                const total=document.createElement('p');total.className='small fw-semibold mt-2 mb-0';total.append('جمع ردیف (ریال): ');const amount=document.createElement('span');amount.dataset.lineTotal='';total.append(amount);row.append(total);find('items').append(row);
            });totals();find('submit').disabled=false;
        }catch(error){if(id===requestId)find('error').textContent=error.message;}
    });
    root.addEventListener('hide.bs.modal',event=>{if(busy)event.preventDefault();});
    root.addEventListener('hidden.bs.modal',()=>{requestId++;clear();order.disabled=false;});
    form.addEventListener('submit',async event=>{
        event.preventDefault();if(busy||!preview)return;const prices={};root.querySelectorAll('[data-price-id]').forEach(input=>prices[input.dataset.priceId]=ascii(input.value));
        const data={order:order.value,token:preview.token,days:ascii(form.elements.days.value),prices};busy=true;find('error').textContent='';root.querySelectorAll('button,input,select').forEach(control=>control.disabled=true);
        try{await json(await fetch(root.dataset.url,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':form.querySelector('[name=csrfmiddlewaretoken]').value,Accept:'application/json'},body:JSON.stringify(data)}));location.reload();}
        catch(error){find('error').textContent=error.message+' در صورت قطع ارتباط، پیش از تلاش مجدد فهرست را بررسی کنید.';}
        finally{busy=false;root.querySelectorAll('button,input,select').forEach(control=>control.disabled=false);}
    });
});
