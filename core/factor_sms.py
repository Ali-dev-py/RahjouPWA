"""Server-only factor-ready SMS integration (SmartSMS REST)."""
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


class SMSRejected(ValueError):
    pass


class SMSUnknown(ValueError):
    pass


def validate_configuration():
    if not settings.SMS_USERNAME or not settings.SMS_API_KEY or not settings.SMS_SENDER:
        raise ValueError('نام کاربری، کلید API و شماره اختصاصی فرستنده پیامک را در تنظیمات سرور ثبت کنید.')


REJECTION_MESSAGES = {
    '0': 'نام کاربری یا کلید API پیامک صحیح نیست.',
    '2': 'اعتبار حساب پیامک کافی نیست.',
    '4': 'تعداد گیرندگان پیامک بیش از حد مجاز است.',
    '5': 'شماره فرستنده پیامک معتبر نیست.',
    '7': 'متن پیامک توسط سامانه فیلتر شده است؛ پیش از تلاش مجدد پنل پیامک را بررسی کنید.',
    '9': 'ارسال وب‌سرویس از خط عمومی مجاز نیست؛ شماره اختصاصی تنظیم کنید.',
    '-1': 'تعداد متن‌ها و گیرندگان پیامک یکسان نیست.',
    '14': 'سامانه پیامک متن حاوی لینک را نپذیرفت.',
    '15': 'سامانه پیامک درج «لغو11» در انتهای متن را الزامی می‌داند.',
}


def provider_request(payload):
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    request = urllib.request.Request('https://rest.payamak-panel.com/api/SmartSMS/SendMultiple', data=body,
        headers={'Content-Type': 'application/json; charset=utf-8', 'Accept': 'application/json'}, method='POST')
    # Credentials belong only to this HTTPS JSON body. Never forward them on redirect or retry a send.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=20) as response:
            result = json.loads(response.read(65536))
    except urllib.error.HTTPError as exc:
        # The documented SendMultiple rejection is HTTP 400 with ReqStatus/Message.
        # Do not expose the raw body or Message: they may contain sensitive data.
        if exc.code == 400:
            try:
                result = json.loads(exc.read(65536))
            except (ValueError, OSError):
                raise SMSUnknown('پاسخ قطعی از سامانه پیامک دریافت نشد؛ پنل پیامک را بررسی کنید.') from None
            if isinstance(result, dict):
                code = result.get('ReqStatus')
                if type(code) in (int, str) and str(code) in REJECTION_MESSAGES:
                    raise SMSRejected(REJECTION_MESSAGES[str(code)]) from None
        raise SMSUnknown('پاسخ قطعی از سامانه پیامک دریافت نشد؛ پنل پیامک را بررسی کنید.') from None
    except (urllib.error.URLError, OSError, ValueError):
        raise SMSUnknown('پاسخ قطعی از سامانه پیامک دریافت نشد؛ پنل پیامک را بررسی کنید.') from None
    return result


def send_sms(number, content):
    validate_configuration()
    number = mobile_number(number)
    payload = {'username': settings.SMS_USERNAME, 'password': settings.SMS_API_KEY,
        'from': settings.SMS_SENDER, 'to': [number], 'text': [content]}
    if settings.SMS_SUPPORT_ONE:
        payload['fromSupportOne'] = settings.SMS_SUPPORT_ONE
    if settings.SMS_SUPPORT_TWO:
        payload['fromSupportTwo'] = settings.SMS_SUPPORT_TWO
    result = provider_request(payload)
    if isinstance(result, dict):
        code = result.get('ReqStatus')
        if type(code) in (int, str) and str(code) in REJECTION_MESSAGES:
            raise SMSRejected(REJECTION_MESSAGES[str(code)])
        if type(code) in (int, str) and str(code) == '1':
            recipients = result.get('Result')
            if isinstance(recipients, list) and len(recipients) == 1 and isinstance(recipients[0], dict):
                recipient = recipients[0]
                reference = recipient.get('ID')
                try:
                    matches = mobile_number(recipient.get('Mobile')) == number
                except ValueError:
                    matches = False
                if matches and type(reference) in (int, str) and re.fullmatch(r'[0-9]+', str(reference)) and int(reference) > 0:
                    return str(reference)
    raise SMSUnknown('نتیجه ارسال نامشخص است؛ پنل پیامک را بررسی کنید.')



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
            validate_configuration()
            key = 'factor-sms:' + guid(master.gsalefactormasterid)
            if not cache.add(key, True, timeout=120):
                return JsonResponse({'ok': True, 'status':'pending'}, status=202)
            try:
                send_sms(number, text)
            except SMSUnknown:
                # Unknown acceptance is not proof of failure; never retry automatically.
                return JsonResponse({'ok': True, 'status': 'unknown'})
            return JsonResponse({'ok': True, 'status': 'accepted'})
        except ValueError as exc:
            return JsonResponse({'error':str(exc)}, status=400)
