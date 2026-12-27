"""Atomic sale-request conversion; opening/canceling a draft never writes data."""
import json
import logging
import uuid
from decimal import Decimal, InvalidOperation
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import connections, transaction
from django.db.models import Q
from django.http import JsonResponse, Http404
from django.shortcuts import get_object_or_404
from django.views import View
from .views import PlusLoginRequiredMixin, SaleRequestCreateView, SaleRequestEditView, CRMPrivateResponseMixin
from .models import (Salerequestmaster, Salerequestdetail, Salerequesttovisitor,
                     Prefactormaster, Prefactordetail, Prefactortovisitor,
                     Tblcustomer, Branches, Tblinv, ViewAllvisitors)
from .crm_chat import manager_id, stamp

logger = logging.getLogger(__name__)


def new_guid():
    return str(uuid.uuid4()).upper()


def source_details(master):
    return Salerequestdetail.objects.using('plus').filter(
        Q(gsalerequestmasterid__iexact=master.gsalerequestmasterid) |
        Q(salerequestmasterid=master.pk)).order_by('rowid', 'salerequestdetailid')


def snapshot(master):
    return json.dumps([list(Salerequestmaster.objects.using('plus').filter(pk=master.pk).values()),
                       list(source_details(master).values()),
                       list(Salerequesttovisitor.objects.using('plus').filter(
                           Q(gsalerequestid__iexact=master.gsalerequestmasterid) |
                           Q(salerequestid=master.pk)).order_by('gsalerequesttovisitorid').values())],
                      sort_keys=True, default=str)


def next_number(year):
    # A transaction-scoped table lock serializes numbering, including empty years.
    conn = connections['plus']
    with conn.cursor() as cursor:
        lock = ' WITH (TABLOCKX, HOLDLOCK)' if conn.vendor in ('microsoft', 'mssql') else ''
        cursor.execute('SELECT PreFactorNo FROM PreFactorMaster' + lock + ' WHERE AccYear = %s AND IsBuy = %s', [year, False])
        numbers = [str(row[0]) for row in cursor.fetchall() if str(row[0]).isdigit()]
    last = max(numbers, key=int) if numbers else '000000'
    return str(int(last) + 1).zfill(max(6, len(last)))


class SaleRequestConvertView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def master(self, request, pk, lock=False):
        manager_id(request)
        qs = self._documents(Salerequestmaster)
        if lock:
            qs = qs.select_for_update()
        master = get_object_or_404(qs, gsalerequestmasterid__iexact=str(pk))
        if master.salerequeststatuscode not in (1, 2, 3):
            raise ValueError('این درخواست فروش قابل تبدیل نیست.')
        if Prefactormaster.objects.using('plus').filter(gsalerequestmasterid__iexact=master.gsalerequestmasterid).exists():
            raise ValueError('این درخواست قبلاً تبدیل شده است.')
        return master

    def get(self, request, pk):
        try:
            master = self.master(request, pk)
            helper = SaleRequestCreateView()
            helper.request = request
            context = helper.get_context_data()
            customer = Tblcustomer.objects.using('plus').filter(gcustomerid__iexact=master.gcustomerid).first()
            editor = SaleRequestEditView()
            return JsonResponse(dict(
                token=signing.dumps({'source': snapshot(master), 'user': manager_id(request)}, compress=True, salt='sale-conversion'),
                customer=customer.custname if customer else master.gcustomerid,
                number=master.salerequestno, date=master.salerequestdate,
                branch=master.gbranchid or '', inventory=master.ginvid or '',
                visitor=editor._resolve_existing_visitor_guid(master), descriptions=master.descriptions or '',
                branches=list(context['branches']), inventories=list(context['inventories']),
                visitors=context['visitors'], products=json.loads(context['products_json']),
                items=[dict(id=d.gkalaid, quantity=str(d.quantity or 0), price=str(d.unitprice),
                            description=d.descript or '', discount=str(d.discount or 0), othercost=str(d.othercost or 0)) for d in source_details(master)]))
        except ValueError as exc:
            return JsonResponse({'error': str(exc)}, status=409)

    def post(self, request, pk):
        user = manager_id(request)
        try:
            data = json.loads(request.body)
            if not isinstance(data, dict):
                raise ValueError('اطلاعات نامعتبر است.')
            signed = signing.loads(data.get('token', ''), salt='sale-conversion', max_age=3600)
            with transaction.atomic(using='plus'):
                master = self.master(request, pk, lock=True)
                if signed != {'source': snapshot(master), 'user': user}:
                    return JsonResponse({'error': 'درخواست تغییر کرده است؛ پنجره را ببندید و دوباره تلاش کنید.'}, status=409)
                branch = get_object_or_404(Branches.objects.using('plus'), gbranchid__iexact=str(data.get('branch', '')))
                inventory = get_object_or_404(Tblinv.objects.using('plus'), ginvid__iexact=str(data.get('inventory', '')))
                visitor = None
                if data.get('visitor'):
                    visitor = get_object_or_404(ViewAllvisitors.objects.using('plus').filter(
                        Q(active=True) | Q(active__isnull=True)), gvisitorid__iexact=str(data['visitor']))
                descriptions = str(data.get('descriptions', '')).strip()
                if len(descriptions) > 500:
                    raise ValueError('حداکثر طول توضیحات ۵۰۰ نویسه است.')
                helper = SaleRequestCreateView(); helper.request = request
                products = {p['id'].lower(): p for p in json.loads(helper.get_context_data()['products_json'])}
                originals = {str(d.gkalaid).lower(): d for d in source_details(master)}
                items = data.get('items')
                if not isinstance(items, list) or not 1 <= len(items) <= 500:
                    raise ValueError('بین ۱ تا ۵۰۰ ردیف کالا لازم است.')
                validated = []; seen = set()
                for item in items:
                    key = str(item['id']).lower()
                    if key not in products or key in seen:
                        raise ValueError('کالا نامعتبر یا تکراری است.')
                    seen.add(key)
                    quantity = Decimal(str(item['quantity']))
                    if not quantity.is_finite() or quantity <= 0 or quantity >= Decimal('1e12') or quantity != quantity.quantize(Decimal('.00000001')):
                        raise ValueError('تعداد کالا نامعتبر است.')
                    original = originals.get(key)
                    price = original.unitprice if original else Decimal(str(products[key]['price']))
                    if price < 0 or price >= Decimal('1e18'):
                        raise ValueError('قیمت کالا نامعتبر است.')
                    description = str(item.get('description', '')).strip()
                    if len(description) > 500:
                        raise ValueError('توضیحات ردیف بیش از حد مجاز است.')
                    amounts = []
                    for field in ('discount', 'othercost'):
                        amount = Decimal(str(item.get(field, 0)))
                        if not amount.is_finite() or amount < 0 or amount >= Decimal('1e18') or amount != amount.to_integral_value():
                            raise ValueError('مبلغ تخفیف یا هزینه نامعتبر است.')
                        amounts.append(amount)
                    validated.append((products[key]['id'], quantity, price, description, original, *amounts))
                date, time = stamp(); year = int(date[:4])
                if master.salerequeststatuscode == 1:
                    master.salerequeststatuscode = 3
                    master.gokby = user; master.oktime = time
                    master.save(using='plus', update_fields=['salerequeststatuscode', 'gokby', 'oktime'])
                number = next_number(year)
                copy_fields = ('totalsumefect', 'creditduration', 'gsubdetailid4', 'gsubdetailid5',
                               'gdistributorid', 'gcurrencytypeid', 'centerprojectid1', 'centerprojectid2', 'masrafunitid')
                master_values = {name: getattr(master, name) for name in copy_fields if hasattr(master, name)}
                for i in range(1, 6):
                    master_values[f'prefactordescript{i}'] = getattr(master, f'salerequestdescript{i}', None)
                prefactor = Prefactormaster.objects.using('plus').create(**master_values,
                    prefactorno=number, atfno=number, prefactordate=date, createddate=date, createdtime=time,
                    accyear=year, gprefactormasterid=new_guid(), gsalerequestmasterid=master.gsalerequestmasterid,
                    gcustomerid=master.gcustomerid, gcreatedby=user, gbranchid=branch.gbranchid,
                    ginvid=inventory.ginvid, descriptions=descriptions, gcompanyid=master.gcompanyid,
                    receipttypecode=1, typesalecode=7, transferlocationcode=3, ispersonal=False,
                    prefactorstatuscode=1, facturetype=2, forcevat=False, isbuy=False, currencyrate=1)
                for index, (product, quantity, price, description, original, discount, othercost) in enumerate(validated, 1):
                    values = {}
                    if original:
                        excluded = {'prefactordetailid', 'gprefactordetailid', 'gprefactormasterid', 'uniqueid', 'rowid', 'gsalerequestid'}
                        source_fields = {f.name for f in original._meta.fields}
                        values = {f.name: getattr(original, f.name) for f in Prefactordetail._meta.fields
                                  if f.name in source_fields and f.name not in excluded}
                    values.update(gprefactormasterid=prefactor.gprefactormasterid,
                                  gprefactordetailid=new_guid(), uniqueid=new_guid(), rowid=index,
                                  gsalerequestid=master.gsalerequestmasterid, gkalaid=product,
                                  quantity=quantity, unitprice=price, currencyrate=1, currencyprice=price,
                                  descript=description, discount=discount, othercost=othercost, ginvid=inventory.ginvid, canchangeunitprice=False,
                                  canchangeaward=False, pishdaryaftprice=0, prefactordetailstatuscode=1)
                    Prefactordetail.objects.using('plus').create(**values)
                if visitor:
                    Prefactortovisitor.objects.using('plus').create(
                        prefactorid=prefactor.pk, gprefactorid=prefactor.gprefactormasterid,
                        visitorid=visitor.visitorid, gvisitorid=visitor.gvisitorid,
                        porsant=visitor.poorsant or 0, gprefactortovisitorid=new_guid(), gcompanyid=master.gcompanyid)
                master.salerequeststatuscode = 5
                master.save(using='plus', update_fields=['salerequeststatuscode'])
            return JsonResponse({'ok': True, 'number': number})
        except (ValueError, TypeError, KeyError, InvalidOperation, signing.BadSignature):
            return JsonResponse({'error': 'اطلاعات نامعتبر یا منقضی است؛ مقادیر را بررسی کنید یا پنجره را دوباره باز کنید.'}, status=400)
        except (PermissionDenied, Http404):
            raise
        except Exception:
            logger.exception('Sale request conversion failed')
            return JsonResponse({'error': 'تبدیل انجام نشد. هیچ تغییری ذخیره نشده است؛ دوباره تلاش کنید.'}, status=500)
