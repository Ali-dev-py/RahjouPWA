(() => {
    document.querySelectorAll('[data-factor-sms]').forEach(form => {
        let busy=false;
        form.addEventListener('submit',async event=>{
            event.preventDefault();
            if(busy || !confirm('پیامک آماده‌سازی و ارسال تا ۲۴ ساعت آینده برای مشتری ارسال شود؟'))return;
            const button=form.querySelector('button'),result=form.parentElement.querySelector('[data-sms-result]');
            busy=true;button.disabled=true;result.hidden=true;
            try{
                const response=await fetch(form.action,{method:'POST',body:new FormData(form),headers:{Accept:'application/json'}});
                if(response.redirected)throw Error('نشست منقضی شده است؛ دوباره وارد شوید.');
                const data=await response.json();if(!response.ok)throw Error(data.error||'ارسال انجام نشد.');
                result.className='alert alert-success small mt-2 mb-0';result.textContent='سامانه پیامک درخواست ارسال را پذیرفت.';
            }catch(error){result.className='alert alert-danger small mt-2 mb-0';result.textContent=error.message||'خطای ارتباط؛ پیش از تلاش مجدد پنل پیامک را بررسی کنید.';}
            finally{result.hidden=false;busy=false;button.disabled=false;}
        });
    });
})();
