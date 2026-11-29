"""Read-only installment schedule with recorded-factor visitor attribution."""
from decimal import Decimal
import jdatetime
from django.db.models import Q
from django.utils import timezone

from .income_report import guid, guid_batches, name_key, parse_date, visitor_directory, factor_attribution
from .visitor_assignment import is_visitor
from .models import Salefactormaster, Salefactorghest, Tblcustomer, Areageography


def installment_row(installment, master, customer, today):
    amount, paid = Decimal(installment.ghestprice), Decimal(installment.payprice)
    remaining = max(Decimal(0), amount - paid)
    try:
        due = parse_date(installment.shghestdate)
        days = (due - today).days
        date = due.strftime('%Y/%m/%d')
    except (ValueError, TypeError):
        days, date = None, 'نامشخص'
    status = ('paid' if remaining == 0 else 'unknown' if days is None else
              'overdue' if days < 0 else 'soon' if days <= 7 else 'upcoming')
    labels = {'paid': 'تسویه‌شده', 'unknown': 'تاریخ نامعتبر', 'overdue': 'سررسید گذشته',
              'soon': 'سررسید نزدیک', 'upcoming': 'در انتظار سررسید'}
    return dict(id=str(installment.gsalefactorghestid), factor_id=guid(master.gsalefactormasterid),
                factor_no=master.salefactorno, installment_no=installment.ghestno,
                customer_name=customer, date=date, days=days, amount=amount, paid=paid,
                remaining=remaining, status=status, status_label=labels[status])


def payment_schedule(user, include_filters=False):
    today = jdatetime.date.fromgregorian(date=timezone.localdate())
    restricted = is_visitor(user)
    masters = list(Salefactormaster.objects.using('plus').filter(
        Q(deleteddate__isnull=True) | Q(deleteddate='')))
    if restricted or include_filters:
        visitors, integers, subdetails = visitor_directory()
        assignments = factor_attribution(masters, visitors, integers, subdetails)
    if restricted:
        name = name_key(getattr(user, 'uname', ''))
        allowed = {key for key, row in visitors.items() if name and name_key(row['name']) == name}
        masters = [master for master in masters if assignments.get(guid(master.gsalefactormasterid)) in allowed]
    by_id = {guid(master.gsalefactormasterid): master for master in masters}
    customers = {}
    customer_areas = {}
    for chunk in guid_batches(master.gcustomerid for master in masters):
        for customer in Tblcustomer.objects.using('plus').filter(gcustomerid__in=chunk):
            customers[guid(customer.gcustomerid)] = customer.custname
            if include_filters:
                customer_areas[guid(customer.gcustomerid)] = guid(customer.gareageoghrafiid)
    metadata = {}
    if include_filters:
        areas = {guid(area.gareageographyid): area.name
                 for area in Areageography.objects.using('plus').all()}
        for key, master in by_id.items():
            area_id = customer_areas.get(guid(master.gcustomerid), '')
            area_name = areas.get(area_id, 'بدون منطقه')
            visitor = visitors.get(assignments.get(key), {})
            metadata[key] = dict(area_id=area_id, area_name=area_name,
                                 visitor_name=visitor.get('name', 'بدون ویزیتور'),
                                 branch_id=guid(master.gbranchid))
    rows = []
    for chunk in guid_batches(by_id):
        for installment in Salefactorghest.objects.using('plus').filter(gsalefactormasterid__in=chunk):
            master = by_id.get(guid(installment.gsalefactormasterid))
            if master:
                rows.append(installment_row(installment, master,
                    customers.get(guid(master.gcustomerid), 'مشتری نامشخص'), today))
                rows[-1].update(metadata.get(guid(master.gsalefactormasterid), {}))
    rows.sort(key=lambda row: (row['days'] is None, row['days'] if row['days'] is not None else 0,
                               row['factor_no'], row['installment_no'], row['id']))
    return {'rows': rows, 'reminders': [row for row in rows if restricted and row['status'] == 'soon'],
            'remaining_total': sum((row['remaining'] for row in rows), Decimal(0))}
