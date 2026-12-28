"""Pre-factor approval and read-only stock-order conversion."""
import json
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse, QueryDict
from django.shortcuts import get_object_or_404
from django.views import View
from .views import CRMPrivateResponseMixin, PlusLoginRequiredMixin
from .crm_chat import manager_id, stamp
from .income_report import variants, guid
from .inventory import validate_payload, today_string
from .inventory_orders import order_write_lock, save_order
from .models import Prefactormaster, Prefactordetail, Tblcustomer


def details(master):
    return Prefactordetail.objects.using('plus').filter(
        gprefactormasterid__in=variants([master.gprefactormasterid])).order_by('rowid', 'prefactordetailid')


def snapshot(master):
    return json.dumps([list(Prefactormaster.objects.using('plus').filter(pk=master.pk).values()),
                       list(details(master).values())], sort_keys=True, default=str)


def check_source(master, status):
    if master.prefactorstatuscode != status or master.isbuy:
        raise ValidationError('وضعیت پیش‌فاکتور تغییر کرده یا قابل انجام نیست؛ فهرست را تازه کنید.')
    if guid(master.gorderstockid) not in ('', '00000000-0000-0000-0000-000000000000'):
        raise ValidationError('این پیش‌فاکتور قبلاً به حواله انبار تبدیل شده است.')


def payload(master):
    rows = list(details(master))
    totals = {}
    for row in rows:
        key = guid(row.gkalaid)
        if not key or row.quantity is None or row.quantity <= 0:
            raise ValidationError('پیش‌فاکتور دارای ردیف نامعتبر است.')
        totals[key] = totals.get(key, 0) + row.quantity
    data = QueryDict('', mutable=True)
    data.update(receipt_date=today_string(), inventory=master.ginvid or '', description='')
    data.setlist('product_id[]', list(totals))
    data.setlist('quantity[]', [format(quantity, 'f') for quantity in totals.values()])
    return validate_payload(data, require_branch=False, decimal_quantities=True)


class PreFactorActionView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def master(self, pk, lock=False):
        qs = Prefactormaster.objects.using('plus')
        if lock:
            qs = qs.select_for_update()
        return get_object_or_404(qs, gprefactormasterid__iexact=str(pk))

    def get(self, request, pk):
        user = manager_id(request)
        try:
            master = self.master(pk)
            check_source(master, 2)
            validated = payload(master)
            customer = Tblcustomer.objects.using('plus').filter(gcustomerid__in=variants([master.gcustomerid])).first()
            return JsonResponse({
                'token': signing.dumps({'source': snapshot(master), 'user': user}, salt='prefactor-stock', compress=True),
                'number': master.prefactorno, 'date': validated['date'],
                'customer': customer.custname if customer else master.gcustomerid,
                'inventory': validated['inventory'].invname,
                'description': master.descriptions or '',
                'items': [{'name': product.kalaname, 'quantity': str(quantity),
                           'unit': product.vahed1 or ''} for product, quantity in validated['lines']]})
        except ValidationError as exc:
            return JsonResponse({'error': ' '.join(exc.messages)}, status=400)

    def post(self, request, pk):
        user = manager_id(request)
        action = request.POST.get('action')
        try:
            if action in ('approve', 'disapprove'):
                with transaction.atomic(using='plus'):
                    master = self.master(pk, lock=True)
                    check_source(master, 1 if action == 'approve' else 2)
                    if action == 'approve':
                        date, time = stamp()
                        master.prefactorstatuscode = 2
                        master.gokby = user; master.okdate = date; master.oktime = time
                    else:
                        master.prefactorstatuscode = 1
                        master.gokby = None; master.okdate = None; master.oktime = None
                    master.save(using='plus', update_fields=['prefactorstatuscode', 'gokby', 'okdate', 'oktime'])
                return JsonResponse({'ok': True})
            if action != 'stock':
                raise ValidationError('عملیات نامعتبر است.')
            try:
                signed = signing.loads(request.POST.get('token', ''), salt='prefactor-stock', max_age=1800)
            except signing.BadSignature:
                raise ValidationError('فرم منقضی یا نامعتبر است؛ پنجره را دوباره باز کنید.')
            # Same lock order as inventory posting; an outer transaction covers the link/status too.
            with order_write_lock():
                master = self.master(pk, lock=True)
                check_source(master, 2)
                if signed != {'source': snapshot(master), 'user': user}:
                    raise ValidationError('پیش‌فاکتور تغییر کرده است؛ پنجره را ببندید و دوباره باز کنید.')
                validated = payload(master)
                # The established inventory operation accepts status 4 sources. This transition
                # is invisible until the order, items, ledger and GUID link all commit together.
                master.prefactorstatuscode = 4
                master.save(using='plus', update_fields=['prefactorstatuscode'])
                order = save_order(validated, request.plus_user, master.gprefactormasterid)
                master.gorderstockid = order.gorderstockid
                master.save(using='plus', update_fields=['gorderstockid'])
            return JsonResponse({'ok': True})
        except ValidationError as exc:
            return JsonResponse({'error': ' '.join(exc.messages)}, status=400)
