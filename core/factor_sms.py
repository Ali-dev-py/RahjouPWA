"""Server-only factor-ready SMS integration (Payamak API REST v1.4)."""
import json
import re
import urllib.request
import urllib.error
from decimal import Decimal, localcontext
from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views import View
from .views import CRMPrivateResponseMixin, PlusLoginRequiredMixin
from .crm_chat import manager_id
from .models import Salefactormaster, Salefactordetail, Tblcustomer
from .income_report import variants, guid

DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')


def mobile_number(value):
    text = re.sub(r'[\s\-()]', '', str(value or '').translate(DIGITS))
    if text.startswith('+98'):
        text = '0' + text[3:]
    elif text.startswith('0098'):
        text = '0' + text[4:]
    elif text.startswith('98') and len(text) == 12:
        text = '0' + text[2:]
    if not re.fullmatch(r'09[0-9]{9}', text):
        raise ValueError('شماره موبایل مشتری ثبت نشده یا معتبر نیست؛ ابتدا اطلاعات مشتری را اصلاح کنید.')
    return text


def send_sms(number, content):
    if not settings.SMS_API_KEY:
        raise ValueError('کلید API پیامک در تنظیمات سرور ثبت نشده است.')
    payload = json.dumps({'From': settings.SMS_SENDER, 'ToNumber': number, 'Content': content}, ensure_ascii=False).encode('utf-8')
    request = urllib.request.Request('https://api.payamakapi.ir/api/v1/SMS/Send', data=payload,
        headers={'X-API-KEY': settings.SMS_API_KEY, 'Content-Type': 'application/json', 'Accept': 'application/json'}, method='POST')
    # Never forward credentials to a redirected host; never automatically retry a send.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=20) as response:
            result = json.loads(response.read(65536))
    except (urllib.error.URLError, OSError, ValueError):
        raise ValueError('پاسخ قطعی از سامانه پیامک دریافت نشد؛ پیش از ارسال مجدد، پنل پیامک را بررسی کنید.') from None
    if not isinstance(result, dict) or result.get('Succeeded') is not True:
        raise ValueError('سامانه پیامک ارسال را تأیید نکرد؛ اعتبار، خط NEWS و مجوز ارسال را در پنل بررسی کنید.')
    return result.get('refId')


class FactorSMSView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def post(self, request, pk):
        manager_id(request)
        master = get_object_or_404(Salefactormaster.objects.using('plus').filter(
            Q(deleteddate__isnull=True) | Q(deleteddate='')), gsalefactormasterid__iexact=str(pk))
        customer = get_object_or_404(Tblcustomer.objects.using('plus'), gcustomerid__in=variants([master.gcustomerid]))
        try:
            number = mobile_number(customer.mobile)
            with localcontext() as context:
                context.prec = 60
                # Match the factor-list net amount (line discounts and master discount).
                total = sum((Decimal(row.quantity or 0) * row.unitprice - Decimal(row.discount or 0)
                    for row in Salefactordetail.objects.using('plus').filter(
                        gsalefactormasterid__in=variants([master.gsalefactormasterid]))), Decimal(0)) - Decimal(master.discount or 0)
                amount = f'{int(total):,}'
            fa = lambda value: str(value).translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
            text = (f'{customer.custname}،\n\nفاکتور {fa(master.salefactorno)} شما به مبلغ {fa(amount)} ریال به تاریخ {fa(master.salefactordate)}'
                    '\n\nآماده شده و تا 24 ساعت آینده ارسال میگردد.')
            key = 'factor-sms:' + guid(master.gsalefactormasterid)
            if not cache.add(key, True, timeout=120):
                return JsonResponse({'error':'ارسال این فاکتور اخیراً درخواست شده است؛ پیش از تلاش مجدد پنل پیامک را بررسی کنید.'}, status=429)
            reference = send_sms(number, text)
            return JsonResponse({'ok': True})
        except ValueError as exc:
            return JsonResponse({'error':str(exc)}, status=400)
