(() => {
    document.querySelectorAll('[data-factor-sms]').forEach(form => {
        let busy=false;
        const result=form.parentElement.querySelector('[data-sms-result]');
        const failure=message=>{result.className='alert alert-danger small mt-2 mb-0';result.textContent=message;result.hidden=false;};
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
            }catch(_){/* Unknown network outcome must not be labeled as a confirmed SMS failure. */}
            finally{busy=false;button.disabled=false;}
        });
    });
})();
