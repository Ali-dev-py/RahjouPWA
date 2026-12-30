"""Durable send claims and asynchronous delivery reconciliation, on default DB."""
from datetime import timedelta
from django.utils import timezone
from sms_notifications.models import SMSNotification
from .income_report import guid
from .factor_sms import send_sms, delivery_status, SMSRejected, SMSUnknown


def send_tracked(event_key, kind, customer, factor_id, mobile, text):
    item, created = SMSNotification.objects.using('default').get_or_create(event_key=event_key, defaults={
        'kind':kind, 'customer_id':guid(customer.gcustomerid), 'customer_name':customer.custname or '',
        'factor_id':guid(factor_id), 'status':'sending'})
    if not created:
        return item
    # Persist claim BEFORE the external side effect. Never auto-retry unknown sends.
    try:
        item.reference = send_sms(mobile, text)
        item.status = 'pending'
    except SMSRejected:
        item.status = 'failed'
    except (SMSUnknown, ValueError):
        item.status = 'unknown'
    item.save(using='default', update_fields=['reference','status'])
    return item


def refresh_deliveries(limit=200):
    now = timezone.now()
    items = SMSNotification.objects.using('default').filter(status='pending',
        created_at__lte=now-timedelta(hours=2), created_at__gte=now-timedelta(hours=48))
    from django.db.models import Q
    items = items.filter(Q(checked_at__isnull=True) | Q(checked_at__lte=now-timedelta(minutes=15))).order_by('checked_at','created_at')[:limit]
    for item in items:
        try:
            state = delivery_status(item.reference)
        except ValueError:
            state = 'pending'
        values = {'checked_at':now}
        if state in ('delivered','failed'):
            values['status'] = state
        if state == 'delivered':
            values['delivered_at'] = now
        SMSNotification.objects.using('default').filter(pk=item.pk,status='pending').update(**values)
    # Retain genuinely unknown outcomes; no resending after the provider's lookup window.
    SMSNotification.objects.using('default').filter(status='pending',created_at__lt=now-timedelta(hours=48)).update(status='unknown')


def delivered_history(visible_factors):
    """Only confirmed deliveries for already-authorized factor IDs; never expose bodies."""
    from .income_report import guid_batches
    from django.db import DatabaseError
    import jdatetime
    records = []
    try:
        for batch in guid_batches(visible_factors):
            records.extend(SMSNotification.objects.using('default').filter(kind='due', status='delivered',
                factor_id__in=batch).order_by('-delivered_at')[:100])
    except DatabaseError:
        return []
    records.sort(key=lambda r:r.delivered_at or r.created_at, reverse=True)
    result=[]
    for record in records[:100]:
        date=timezone.localtime(record.delivered_at or record.created_at)
        result.append({'name':record.customer_name,
            'date':jdatetime.date.fromgregorian(date=date.date()).strftime('%Y/%m/%d'),
            'time':date.strftime('%H:%M')})
    return result
