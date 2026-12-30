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
from django.urls import reverse
import uuid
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


class SMSRejected(ValueError):
    pass


class SMSUnknown(ValueError):
    pass


def provider_request(path, payload=None):
    if not settings.SMS_API_KEY:
        raise ValueError('کلید API پیامک در تنظیمات سرور ثبت نشده است.')
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8') if payload is not None else None
    request = urllib.request.Request('https://api.payamakapi.ir/api/v1/' + path, data=body,
        headers={'X-API-KEY': settings.SMS_API_KEY, 'Content-Type': 'application/json', 'Accept': 'application/json'},
        method='POST' if payload is not None else 'GET')
    # Never forward credentials to a redirected host; never automatically retry a send.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=20) as response:
            result = json.loads(response.read(65536))
    except (urllib.error.URLError, OSError, ValueError):
        raise SMSUnknown('پاسخ قطعی از سامانه پیامک دریافت نشد؛ پنل پیامک را بررسی کنید.') from None
    return result


def send_sms(number, content):
    result = provider_request('SMS/Send', {'From': settings.SMS_SENDER, 'ToNumber': number, 'Content': content})
    if isinstance(result, dict) and result.get('Succeeded') is False:
        raise SMSRejected('سامانه پیامک ارسال را رد کرد؛ اعتبار و مجوز خط NEWS را بررسی کنید.')
    if not isinstance(result, dict) or result.get('Succeeded') is not True or not str(result.get('refId', '')).isdigit():
        raise SMSUnknown('نتیجه ارسال نامشخص است؛ پنل پیامک را بررسی کنید.')
    return str(result['refId'])


def delivery_status(reference):
    if not str(reference).isdigit():
        return 'pending'
    result = provider_request('SMS/Delivery/' + str(reference))
    if not isinstance(result, dict) or result.get('Status') is not True:
        return 'pending'
    deliveries = result.get('Deliveries')
    if not isinstance(deliveries, list) or not deliveries:
        return 'pending'
    # The API documents numeric delivery statuses. Unknown shapes/codes are not failures.
    codes = [item.get('Status') if isinstance(item, dict) else None for item in deliveries]
    if any(type(code) is not int for code in codes):
        return 'pending'
    if all(code == 1 for code in codes):
        return 'delivered'
    if any(code in (2, 4, 7, 8) for code in codes):
        return 'failed'
    return 'pending'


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
            if not settings.SMS_API_KEY:
                raise ValueError('کلید API پیامک در تنظیمات سرور ثبت نشده است.')
            key = 'factor-sms:' + guid(master.gsalefactormasterid)
            if not cache.add(key, True, timeout=120):
                return JsonResponse({'ok': True, 'status':'pending'}, status=202)
            from .sms_service import send_tracked
            notification = send_tracked('factor:' + guid(master.gsalefactormasterid) + ':' + str(uuid.uuid4()),
                'factor', customer, master.gsalefactormasterid, number, text)
            if notification.status == 'failed':
                return JsonResponse({'error':'ارسال پیامک رد شد.'}, status=400)
            return JsonResponse({'ok': True, 'notification': notification.pk, 'status': notification.status,
                'status_url': reverse('core:factor_sms_status', kwargs={'pk':pk, 'notificationid':notification.pk})})
        except ValueError as exc:
            return JsonResponse({'error':str(exc)}, status=400)


class FactorSMSStatusView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def get(self, request, pk, notificationid):
        manager_id(request)
        from sms_notifications.models import SMSNotification
        notification = get_object_or_404(SMSNotification.objects.using('default'), pk=notificationid,
            kind='factor', factor_id=guid(pk))
        # Poll local persisted state only; delivery lookup runs in the scheduled worker.
        return JsonResponse({'status': notification.status,
            'error': 'تحویل پیامک ناموفق بود.' if notification.status == 'failed' else ''})
