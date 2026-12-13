"""Visit planning dates, identity-safe inserts and report-based reconciliation."""
import uuid
import jdatetime
from django.core.exceptions import ValidationError
from django.db import connections
from django.utils import timezone
from .models import Visitplans, Visitreports
from .income_report import guid, variants, guid_batches


def today():
    return jdatetime.date.fromgregorian(date=timezone.localdate())


def date_key(day):
    return day.strftime('%Y/%m/%d')


def parse_date(value):
    try:
        value = str(value).translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789'))
        year, month, day = map(int, value.split('/'))
        result = jdatetime.date(year, month, day)
        if not 1300 <= year <= 1600:
            raise ValueError()
        return result
    except (ValueError, TypeError):
        raise ValidationError('تاریخ شمسی معتبر به صورت ۱۴۰۵/۰۱/۰۱ وارد کنید.')


def insert_plan(visitor, customer, creator, day):
    values = dict(gplanid=str(uuid.uuid4()).upper(), gvisitorid=visitor,
                  gcustomerid=customer, gcreatorid=creator, plandate=day,
                  status='pending', createdat=date_key(today()))
    connection = connections['plus']
    q = connection.ops.quote_name
    columns = ', '.join(q(Visitplans._meta.get_field(key).column) for key in values)
    with connection.cursor() as cursor:
        cursor.execute('INSERT INTO ' + q(Visitplans._meta.db_table) + ' (' + columns +
                       ') VALUES (' + ', '.join(['%s'] * len(values)) + ')', list(values.values()))


def reconcile(plans):
    """A persisted voice for the assigned visitor/customer/date completes the plan.

    No provider dependency: a failed summary still counts as a recorded visit.
    Never count another visitor, another date, or a row without audio.
    """
    plans = list(plans)
    if not plans:
        return {}
    by_key = {}
    for customer_ids in guid_batches({p.gcustomerid for p in plans}):
        reports = Visitreports.objects.using('plus').filter(
            gvisitorid__in=variants({p.gvisitorid for p in plans}),
            gcustomerid__in=customer_ids,
            visitdate__in={p.plandate for p in plans}).exclude(audiopath__isnull=True).exclude(audiopath='').order_by('-visitid')
        for report in reports:
            by_key.setdefault((guid(report.gvisitorid), guid(report.gcustomerid), report.visitdate), report)
    current = date_key(today())
    for plan in plans:
        report = by_key.get((guid(plan.gvisitorid), guid(plan.gcustomerid), plan.plandate))
        status = 'complete' if report or plan.status in ('complete', 'completed') else ('missed' if plan.plandate < current else 'pending')
        if plan.status != status:
            Visitplans.objects.using('plus').filter(gplanid=plan.gplanid).update(status=status)
            plan.status = status
    return by_key


def latest_customer_reports(customer_ids):
    """Latest row per customer for planner disclosures, independently of plan date.

    Completion still requires the assigned visitor's recording on the plan date.
    Do not fall back to an older summary if the newest report is still processing.
    """
    latest = {}
    for batch in guid_batches(customer_ids):
        reports = Visitreports.objects.using('plus').filter(gcustomerid__in=batch).only(
            'gvisitid', 'gcustomerid', 'summary', 'visitid').order_by('-visitid', '-gvisitid')
        for report in reports:
            latest.setdefault(guid(report.gcustomerid), report)
    return latest
