"""Read-only, customer-account FIFO settlement and visitor-scoped due reminders."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
import jdatetime
from django.db.models import Q
from django.utils import timezone

from .income_report import guid, guid_batches, name_key, parse_date, visitor_directory, factor_attribution
from .visitor_assignment import is_visitor
from .transaction_styling import void_payment, cancelled_factor_status, normalized_text
from .models import Salefactormaster, Salefactorghest, Tblcustomer, Areageography, Tblsanadrad, Salefactorstatus, Salefactordetail


def installment_row(installment, master, customer, today):
    amount, paid = Decimal(installment.ghestprice or 0), Decimal(0)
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
                customer_id=guid(master.gcustomerid), customer_name=customer, date=date, days=days, amount=amount, paid=paid,
                remaining=remaining, status=status, status_label=labels[status])


def payment_schedule(user, include_filters=False, as_of=None):
    today = as_of or jdatetime.date.fromgregorian(date=timezone.localdate())
    restricted = is_visitor(user)
    masters = list(Salefactormaster.objects.using('plus').filter(
        Q(deleteddate__isnull=True) | Q(deleteddate='')))
    def existed(master):
        try:
            return parse_date(master.salefactordate) <= today
        except (ValueError, TypeError):
            return True
    masters = [master for master in masters if existed(master)]
    if restricted or include_filters:
        visitors, integers, subdetails = visitor_directory()
        assignments = factor_attribution(masters, visitors, integers, subdetails)
    visible = None
    if restricted:
        name = name_key(getattr(user, 'uname', ''))
        allowed = {key for key, row in visitors.items() if name and name_key(row['name']) == name}
        visible = {guid(master.gsalefactormasterid) for master in masters
                   if assignments.get(guid(master.gsalefactormasterid)) in allowed}
        customer_ids = {guid(master.gcustomerid) for master in masters
                        if guid(master.gsalefactormasterid) in visible}
        masters = [master for master in masters if guid(master.gcustomerid) in customer_ids]
    statuses = {row.salefactorstatuscode: row.salefactorstatusname
                for row in Salefactorstatus.objects.using('plus').all()}
    masters = [master for master in masters if not cancelled_factor_status(statuses.get(master.salefactorstatuscode))]

    by_id = {guid(master.gsalefactormasterid): master for master in masters}
    customers = {}
    customer_areas = {}
    customer_accounts = {}
    for chunk in guid_batches(master.gcustomerid for master in masters):
        for customer in Tblcustomer.objects.using('plus').filter(gcustomerid__in=chunk):
            customers[guid(customer.gcustomerid)] = customer.custname
            customer_accounts[guid(customer.gcustomerid)] = guid(customer.gsubdetailid)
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
    # Allocate for the complete customer account before hiding other visitors' factors.
    credits, opening = defaultdict(Decimal), defaultdict(Decimal)
    for chunk in guid_batches(customer_accounts.values()):
        entries = Tblsanadrad.objects.using('plus').filter(gsubdetailid__in=chunk).select_related('gsanadid')
        for entry in entries:
            voucher = entry.gsanadid
            if void_payment(entry, voucher) or (voucher and voucher.deleteddate):
                continue
            if as_of is not None:
                try:
                    posted = parse_date(voucher.sanaddate) if voucher else None
                except (ValueError, TypeError):
                    posted = None
                if posted is None and entry.createddate:
                    posted = jdatetime.date.fromgregorian(date=timezone.localtime(entry.createddate).date()
                        if timezone.is_aware(entry.createddate) else entry.createddate.date())
                if posted is None or posted > today:
                    continue
            account = guid(entry.gsubdetailid)
            credit = max(Decimal(0), Decimal(entry.credit or 0))
            if 'افتتاحیه' in normalized_text(entry.description or ''):
                opening[account] += Decimal(entry.debit or 0) - credit
            else:
                credits[account] += credit
    available = {account: max(Decimal(0), credits[account] - opening[account])
                 for account in set(credits) | set(opening)}
    totals = defaultdict(Decimal)
    for chunk in guid_batches(by_id):
        for detail in Salefactordetail.objects.using('plus').filter(gsalefactormasterid__in=chunk).only(
                'gsalefactormasterid', 'quantity', 'unitprice', 'discount'):
            totals[guid(detail.gsalefactormasterid)] += (Decimal(detail.quantity or 0)
                * Decimal(detail.unitprice or 0) - Decimal(detail.discount or 0))
    by_factor = defaultdict(list)
    for row in rows:
        by_factor[row['factor_id']].append(row)
    def factor_order(master):
        try:
            date = parse_date(master.salefactordate).toordinal()
        except (ValueError, TypeError):
            date = 0  # Unknown historical dates consume credit before newer invoices.
        return date, master.salefactormasterid, guid(master.gsalefactormasterid)
    for master in sorted(masters, key=factor_order):
        key = guid(master.gsalefactormasterid)
        account = customer_accounts.get(guid(master.gcustomerid), '')
        if key in totals:
            amount = max(Decimal(0), totals[key] - Decimal(master.discount or 0))
        else:
            amount = sum((max(Decimal(0), row['amount']) for row in by_factor[key]), Decimal(0))
        paid = min(amount, available.get(account, Decimal(0))) if account else Decimal(0)
        if account:
            available[account] = available.get(account, Decimal(0)) - paid
        # Factor allocation follows invoice date; installments consume its allocation by due date.
        factor_rows = sorted(by_factor[key], key=lambda r: (r['days'] is None,
                             r['days'] or 0, r['installment_no'], r['id']))
        left = amount
        for row in factor_rows:
            row['amount'] = min(max(Decimal(0), row['amount']), left)
            left -= row['amount']
        if left > 0:
            from types import SimpleNamespace
            try:
                due_date = (parse_date(master.salefactordate) +
                            timedelta(days=int(master.creditduration or 0))).strftime('%Y/%m/%d')
            except (ValueError, TypeError, OverflowError):
                due_date = None
            fallback = installment_row(SimpleNamespace(ghestprice=left,
                gsalefactorghestid='fifo-' + key, ghestno=len(factor_rows) + 1,
                shghestdate=due_date), master, customers.get(guid(master.gcustomerid), 'مشتری نامشخص'), today)
            fallback.update(metadata.get(key, {}))
            factor_rows.append(fallback)
            rows.append(fallback)
        for row in factor_rows:
            try:
                factor_days = (today - parse_date(master.salefactordate)).days
            except (ValueError, TypeError):
                factor_days = None
            row.update(factor_date=master.salefactordate, factor_days=factor_days)
            row.update(opening_debt=max(Decimal(0), opening[account]),
                       opening_paid=min(max(Decimal(0), opening[account]), credits[account]),
                       opening_remaining=max(Decimal(0), opening[account] - credits[account]),
                       account_credits=credits[account])
            row['paid'] = min(row['amount'], paid)
            paid -= row['paid']
            row['remaining'] = row['amount'] - row['paid']
            if not row['remaining']:
                row['status'], row['status_label'] = 'paid', 'تسویه‌شده'
    if visible is not None:
        rows = [row for row in rows if row['factor_id'] in visible]
    rows.sort(key=lambda row: (row['days'] is None, row['days'] if row['days'] is not None else 0,
                               row['factor_no'], row['installment_no'], row['id']))
    return {'rows': rows, 'reminders': [row for row in rows if restricted and row['status'] in ('soon', 'overdue')],
            'remaining_total': sum((row['remaining'] for row in rows), Decimal(0))}


def factor_sections(rows):
    """One factor card; its due date is the earliest still-unpaid installment."""
    factors = {}
    for row in rows:
        key = row['factor_id']
        if key not in factors:
            factors[key] = dict(row, amount=Decimal(0), paid=Decimal(0), remaining=Decimal(0),
                                due_remaining=Decimal(0), installments=[])
        factor = factors[key]
        factor['installments'].append(row)
        for field in ('amount', 'paid', 'remaining'):
            factor[field] += row[field]
        if row['days'] is not None and row['days'] <= 0:
            factor['due_remaining'] += row['remaining']
    for factor in factors.values():
        candidates = [r for r in factor['installments'] if r['remaining'] > 0] or factor['installments']
        due = min(candidates, key=lambda r: (r['days'] is None, r['days'] or 0, r['id']))
        factor.update(date=due['date'], days=due['days'], status=due['status'])
        factor['overdue_days'] = max(0, -due['days']) if due['days'] is not None else None
        factor['until_due'] = max(0, due['days']) if due['days'] is not None else None
        del factor['installments']
    return list(factors.values())


def customer_search_key(value):
    """Match Persian/Arabic spelling, diacritics, spacing and digit variants."""
    import unicodedata
    text = unicodedata.normalize('NFKC', str(value or '')).translate(str.maketrans(
        'يك۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', 'یک01234567890123456789'))
    text = ''.join(c for c in text if not unicodedata.combining(c) and c not in '\u0640\u200e\u200f')
    return ' '.join(text.replace('\u200c', ' ').replace('\u200d', ' ').casefold().split())
