"""Atomic factor creation from an unconsumed warehouse order and its pre-factor."""
import json
import uuid
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import timedelta
import jdatetime
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import connections, models, transaction
from django.db.models import Exists, OuterRef
from django.db.models.functions import Lower
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views import View
from .views import CRMPrivateResponseMixin, PlusLoginRequiredMixin
from .models import (Tblorderstock, Tblorderstockitems, Prefactormaster, Prefactordetail,
                     Prefactortovisitor, Salefactormaster, Salefactordetail,
                     Salefactortovisitor, Salefactororderstock, Salefactorghest,
                     Tblcustomer, Tblkala, Tblinv, Branches, ViewAllvisitors)
from .income_report import guid, variants, guid_batches
from .crm_chat import manager_id, stamp, insert_counter
from .inventory import DIGITS

ZERO = '00000000-0000-0000-0000-000000000000'
ACCOUNT = 'B7CF7AA6-7EC2-4B8B-8825-E450656D03CB'

def new_guid():
    return str(uuid.uuid4()).upper()


def eligible_orders():
    linked = Salefactororderstock.objects.using('plus').annotate(
        order_key=Lower('orderstockid')).filter(order_key=OuterRef('order_key'))
    return Tblorderstock.objects.using('plus').annotate(order_key=Lower('gorderstockid')).annotate(
        used=Exists(linked)).filter(used=False)


def source(pk, lock=False):
    qs = eligible_orders()
    if lock:
        qs = qs.select_for_update()
    order = get_object_or_404(qs, gorderstockid__iexact=str(pk))
    masters = Prefactormaster.objects.using('plus')
    if lock:
        masters = masters.select_for_update()
    master = get_object_or_404(masters, gprefactormasterid__in=variants([order.gprefactorid]))
    if master.isbuy:
        raise ValidationError('پیش فاکتور خرید قابل تبدیل به فاکتور فروش نیست.')
    rows = list(Prefactordetail.objects.using('plus').filter(
        gprefactormasterid__in=variants([master.gprefactormasterid])).order_by('rowid', 'prefactordetailid'))
    if not rows or len(rows) > 500:
        raise ValidationError('پیش فاکتور باید بین ۱ تا ۵۰۰ ردیف کالا داشته باشد.')
    for row in rows:
        if row.quantity is None or row.quantity <= 0 or row.unitprice < 0:
            raise ValidationError('ردیف کالا نامعتبر است.')
    customer = get_object_or_404(Tblcustomer.objects.using('plus'), gcustomerid__in=variants([master.gcustomerid]))
    if guid(customer.gsubdetailid) in ('', ZERO):
        raise ValidationError('تفصیلی مشتری تعریف نشده است.')
    return order, master, rows, customer


def snapshot(order, master, rows, customer):
    def values(obj):
        return {f.name: getattr(obj, f.attname) for f in obj._meta.fields}
    return json.dumps([values(order), values(master), [values(row) for row in rows],
                       values(customer), list(Tblorderstockitems.objects.using('plus').filter(
                           gorderstockid__in=variants([order.gorderstockid])).order_by('orderstockitemsid').values()),
                       list(Prefactortovisitor.objects.using('plus').filter(
                           gprefactorid__in=variants([master.gprefactormasterid])).order_by('prefactortovisitorid').values())],
                      sort_keys=True, default=str)


def defaults(model):
    """Explicit initial values for required legacy fields not represented in a pre-factor."""
    values = {}
    for field in model._meta.fields:
        if field.primary_key or field.null:
            continue
        if isinstance(field, models.DateTimeField):
            values[field.name] = timezone.now()
        elif isinstance(field, models.BooleanField):
            values[field.name] = False
        elif isinstance(field, (models.IntegerField, models.DecimalField)):
            values[field.name] = 0
        else:
            values[field.name] = ''
    return values


def copy_shared(model, original, excluded):
    names = {field.name for field in original._meta.fields}
    return {field.name: getattr(original, field.name) for field in model._meta.fields
            if field.name in names and field.name not in excluded and not field.primary_key
            and (getattr(original, field.name) is not None or field.null)}


def money(value):
    return value.quantize(Decimal('1'), rounding=ROUND_HALF_UP)


def price_rows(rows, supplied):
    if not isinstance(supplied, dict) or set(supplied) - {row.gprefactordetailid for row in rows if row.unitprice == 0}:
        raise ValidationError('تغییر قیمت فقط برای ردیف‌های بدون قیمت مجاز است.')
    result = []; total = Decimal(0)
    for row in rows:
        price = row.unitprice
        if price == 0:
            try:
                price = Decimal(str(supplied.get(row.gprefactordetailid, '0')).translate(DIGITS))
            except InvalidOperation:
                raise ValidationError('قیمت نامعتبر است.')
            if not price.is_finite() or price < 0 or price >= Decimal('1e14') or price != price.quantize(Decimal('.000001')):
                raise ValidationError('قیمت باید مثبت یا صفر و حداکثر ۶ رقم اعشار باشد.')
        net = row.quantity * price + (row.othercost or 0) - (row.discount or 0)
        result.append((row, price, net)); total += net
    total = money(total)
    if total < 0 or total >= Decimal('1e18'):
        raise ValidationError('جمع فاکتور خارج از محدوده مجاز است.')
    return result, total


def next_number(year):
    conn = connections['plus']; lock = ' WITH (TABLOCKX, HOLDLOCK)' if conn.vendor in ('microsoft', 'mssql') else ''
    with conn.cursor() as cursor:
        cursor.execute('SELECT SaleFactorNo FROM SaleFactorMaster' + lock + ' WHERE AccYear = %s', [year])
        numbers = [str(row[0]).translate(DIGITS) for row in cursor.fetchall()]
    last = max((number for number in numbers if number.isascii() and number.isdigit()), key=int, default='000000')
    return str(int(last) + 1).zfill(max(6, len(last)))


class FactorCreateView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def get(self, request):
        user = manager_id(request)
        try:
            if not request.GET.get('order'):
                orders = list(eligible_orders().order_by('-orderstockid'))
                customer_ids = {}
                for batch in guid_batches(order.gprefactorid for order in orders):
                    customer_ids.update({guid(master.gprefactormasterid): master.gcustomerid for master in
                        Prefactormaster.objects.using('plus').filter(gprefactormasterid__in=batch).only('gprefactormasterid', 'gcustomerid')})
                names = {}
                for batch in guid_batches(customer_ids.values()):
                    names.update({guid(customer.gcustomerid): customer.custname for customer in
                        Tblcustomer.objects.using('plus').filter(gcustomerid__in=batch).only('gcustomerid', 'custname')})
                return JsonResponse({'orders': [{'id': order.gorderstockid, 'number': order.orderstockno,
                    'date': order.orderstockdate,
                    'customer': names.get(guid(customer_ids.get(guid(order.gprefactorid)))) or 'مشتری نامشخص'} for order in orders]})
            order, master, rows, customer = source(request.GET['order'])
            products = {}
            for batch in guid_batches(row.gkalaid for row in rows):
                products.update({guid(p.gkalaid): p.kalaname for p in Tblkala.objects.using('plus').filter(gkalaid__in=batch)})
            inventory = Tblinv.objects.using('plus').filter(ginvid__in=variants([master.ginvid])).first()
            branch = Branches.objects.using('plus').filter(gbranchid__in=variants([master.gbranchid])).first()
            visitor_ids = list(Prefactortovisitor.objects.using('plus').filter(
                gprefactorid__in=variants([master.gprefactormasterid])).values_list('gvisitorid', flat=True))
            visitors = []
            for batch in guid_batches(visitor_ids):
                visitors.extend(v.vizitorname or v.personname or '' for v in ViewAllvisitors.objects.using('plus').filter(gvisitorid__in=batch))
            _, total = price_rows(rows, {})
            return JsonResponse({'token': signing.dumps({'source': snapshot(order, master, rows, customer), 'user': user}, salt='factor-create', compress=True),
                'customer': customer.custname, 'prefactor': master.prefactorno, 'date': stamp()[0],
                'prefactor_date': master.prefactordate, 'branch': branch.branchname if branch else '',
                'visitors': '، '.join(visitors), 'inventory': inventory.invname if inventory else '', 'description': master.descriptions or '',
                'total': str(total), 'items': [{'id': r.gprefactordetailid, 'name': products.get(guid(r.gkalaid), r.gkalaid),
                    'quantity': str(r.quantity), 'price': str(r.unitprice), 'discount': str(r.discount or 0),
                    'othercost': str(r.othercost or 0), 'description': r.descript or ''} for r in rows]})
        except ValidationError as exc:
            return JsonResponse({'error': ' '.join(exc.messages)}, status=400)

    def post(self, request):
        user = manager_id(request)
        try:
            data = json.loads(request.body)
            if not isinstance(data, dict):
                raise ValidationError('اطلاعات نامعتبر است.')
            days_text = str(data.get('days', '')).translate(DIGITS)
            if not days_text.isascii() or not days_text.isdigit() or not 0 <= int(days_text) <= 36500:
                raise ValidationError('روز سررسید باید عددی بین صفر تا ۳۶۵۰۰ باشد.')
            days = int(days_text)
            signed = signing.loads(data.get('token', ''), salt='factor-create', max_age=1800)
            with transaction.atomic(using='plus'):
                # Serialize missing association/number/counter allocation, including empty tables.
                conn = connections['plus']
                if conn.vendor in ('microsoft', 'mssql'):
                    with conn.cursor() as cursor:
                        cursor.execute('SELECT TOP (1) [SalefactorOrderStockId] FROM [SalefactorOrderStock] WITH (TABLOCKX, HOLDLOCK)'); cursor.fetchone()
                order, master, rows, customer = source(data.get('order', ''), lock=True)
                if signed != {'source': snapshot(order, master, rows, customer), 'user': user}:
                    raise ValidationError('اطلاعات تغییر کرده است؛ حواله را دوباره انتخاب کنید.')
                lines, total = price_rows(rows, data.get('prices', {}))
                date, time = stamp(); year = int(date[:4]); number = next_number(year)
                values = defaults(Salefactormaster)
                values.update(copy_shared(Salefactormaster, master, {'gcreatedby','createddate','gokby','okdate','atfno','gorderstockid','lastupdateddate','glastupdatedby'}))
                values.update(salefactorno=number, atfno=number, salefactordate=date, salefactortime=time,
                    gsalefactormasterid=new_guid(), salefactorstatuscode=1, mabnakind=4, accyear=year, createddate=date,
                    gcreatedby=user, gorderstockid=order.gorderstockid, salefactordesc=master.descriptions,
                    creditduration=days, prefactorcreditduration=master.creditduration or 0)
                for i in range(1,6): values[f'salefactordescript{i}'] = getattr(master, f'prefactordescript{i}')
                factor = Salefactormaster.objects.using('plus').create(**values)
                for index, (row, price, net) in enumerate(lines, 1):
                    values = defaults(Salefactordetail)
                    values.update(copy_shared(Salefactordetail, row, {'uniqueid','okby','okdate','okdesc','rowid'}))
                    values.update(gsalefactordetailid=new_guid(), gsalefactormasterid=factor.gsalefactormasterid,
                        uniqueid=new_guid(), gorderstockid=order.gorderstockid, ginvid=master.ginvid,
                        unitprice=price, orginalunitprice=price, currencyprice=price, sumcurrencyprice=net,
                        rowid=index, salefactordetailstatuscode=1)
                    Salefactordetail.objects.using('plus').create(**values)
                for visitor in Prefactortovisitor.objects.using('plus').filter(gprefactorid__in=variants([master.gprefactormasterid])):
                    Salefactortovisitor.objects.using('plus').create(salefactorid=factor.pk, gsalefactorid=factor.gsalefactormasterid,
                        visitorid=visitor.visitorid, gvisitorid=visitor.gvisitorid, porsant=visitor.porsant,
                        istafzil5=visitor.istafzil5, gcompanyid=visitor.gcompanyid, salereturn=0,
                        gsalefactortovisitorid=new_guid(), porsantprice=0)
                Salefactororderstock.objects.using('plus').create(salefactororderstockid=new_guid(),
                    salefactorid=factor.gsalefactormasterid, orderstockid=order.gorderstockid)
                due = (jdatetime.datetime.strptime(date, '%Y/%m/%d').date() + timedelta(days=days)).strftime('%Y/%m/%d')
                ghest = {field.name: ZERO for field in Salefactorghest._meta.fields if field.name.startswith('g')}
                ghest.update(ghestno=1, ghestprice=total, payprice=0, gsalefactorghestid=new_guid(),
                    gsalefactormasterid=factor.gsalefactormasterid, usercreate=False, daryafttypecode=0,
                    gsubdetailid=customer.gsubdetailid, gaccid=ACCOUNT, shghestdate=due, shpaydate='')
                insert_counter(Salefactorghest, 'salefactorghestid', ghest)
                master.prefactorstatuscode = 5
                master.save(using='plus', update_fields=['prefactorstatuscode'])
            return JsonResponse({'ok': True, 'number': number})
        except (signing.BadSignature, ValueError, TypeError, KeyError, InvalidOperation):
            return JsonResponse({'error':'اطلاعات نامعتبر یا منقضی است؛ حواله را دوباره انتخاب کنید.'}, status=400)
        except ValidationError as exc:
            return JsonResponse({'error':' '.join(exc.messages)}, status=400)
