(() => {
    document.querySelectorAll('[data-factor-sms]').forEach(form => {
        let busy=false;
        const result=form.parentElement.querySelector('[data-sms-result]');
        const failure=message=>{result.className='alert alert-danger small mt-2 mb-0';result.textContent=message;result.hidden=false;};
        let timer, attempts=0;
        const check=async url=>{
            clearTimeout(timer);
            if(attempts++>=180)return;
            try {const response=await fetch(url,{headers:{Accept:'application/json'},cache:'no-store'});
                if(response.redirected || response.status===403 || response.status===404)return;
                if(response.ok){
                    const data=await response.json();
                    if(data.status==='failed'){failure(data.error||'تحویل پیامک ناموفق بود.');return;}
                    if(['delivered','unknown'].includes(data.status))return;
                }
            } catch (_) {} // A failed lookup is not a failed SMS.
            timer=setTimeout(()=>check(url),60000);
        };
        window.addEventListener('pagehide',()=>clearTimeout(timer));
        if(form.dataset.statusUrl)check(form.dataset.statusUrl);
        form.addEventListener('submit',async event=>{
            event.preventDefault();
            if(busy || !confirm('پیامک آماده‌سازی و ارسال تا ۲۴ ساعت آینده برای مشتری ارسال شود؟'))return;
            const button=form.querySelector('button');
            busy=true;button.disabled=true;result.hidden=true;
            try{
                const response=await fetch(form.action,{method:'POST',body:new FormData(form),headers:{Accept:'application/json'}});
                if(response.redirected)return;
                const data=await response.json();if(!response.ok){failure(data.error||'ارسال انجام نشد.');return;}
                if(data.status==='failed')failure('تحویل پیامک ناموفق بود.');
                else if(data.status_url){attempts=0;form.dataset.statusUrl=data.status_url;check(data.status_url);}
            }catch(_){/* Unknown network outcome must not be labeled as a confirmed SMS failure. */}
            finally{busy=false;button.disabled=false;}
        });
    });
})();
