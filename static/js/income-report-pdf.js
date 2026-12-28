/* Render bounded A4 pages independently so large reports never need one huge canvas. */
(() => {
    const root = document.getElementById('income-report-export'); if (!root) return;
    const status = document.querySelector('[data-export-status]'), button = document.querySelector('[data-export-download]');
    let busy=false,paginated=false;
    const paginate = () => {
        if (paginated) return;
        const first=root.querySelector('.report-page'), rows=[...first.querySelectorAll('tbody tr')];
        const template=first.cloneNode(true);template.querySelector('tbody').replaceChildren();first.querySelector('tbody').replaceChildren();
        let page=first, body=first.querySelector('tbody');
        rows.forEach(row=>{
            body.append(row);
            if (page.querySelector('table').getBoundingClientRect().bottom > page.getBoundingClientRect().top+1060 && body.children.length>1) {
                row.remove();page=template.cloneNode(true);root.append(page);body=page.querySelector('tbody');body.append(row);
            }
        });
        const pages=[...root.querySelectorAll('.report-page')];
        pages.forEach((page,index)=>page.querySelector('.page-number').textContent=`صفحه ${(index+1).toLocaleString('fa-IR')} از ${pages.length.toLocaleString('fa-IR')}`);
        paginated=true;
    };
    const download=async()=>{
        if(busy)return;busy=true;button.disabled=true;status.textContent='در حال آماده‌سازی PDF…';
        try {
            if (!window.jspdf?.jsPDF || !window.html2canvas) throw Error('PDF libraries unavailable');
            if(document.fonts?.ready)await document.fonts.ready;
            paginate();
            const pdf=new window.jspdf.jsPDF({orientation:'portrait',unit:'mm',format:'a4',compress:true});
            const pages=[...root.querySelectorAll('.report-page')];
            for(let index=0;index<pages.length;index++){
                if(index)pdf.addPage();
                const canvas=await window.html2canvas(pages[index],{scale:2,useCORS:true,backgroundColor:'#ffffff'});
                pdf.addImage(canvas.toDataURL('image/jpeg',.95),'JPEG',0,0,210,297);
                canvas.width=0;canvas.height=0;
            }
            pdf.save(root.dataset.filename);status.textContent='PDF آماده و دانلود آغاز شد.';
        }catch(_){status.textContent='ساخت PDF انجام نشد؛ اتصال اینترنت را بررسی کرده و دوباره تلاش کنید.';}
        finally{busy=false;button.disabled=false;}
    };
    button.addEventListener('click',download);window.addEventListener('load',download);
})();
