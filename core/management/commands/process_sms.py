"""Invoke every 15 minutes; live SMS requires explicit --send."""
from types import SimpleNamespace
from collections import defaultdict
from decimal import Decimal
import jdatetime
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from core.payment_dues import payment_schedule
from core.income_report import guid, guid_batches
from core.models import Tblcustomer
from core.factor_sms import mobile_number
from core.sms_service import send_tracked, refresh_deliveries


class Command(BaseCommand):
    help = 'Reconcile SMS deliveries and send due reminders (dry-run unless --send).'

    def add_arguments(self, parser):
        parser.add_argument('--send', action='store_true', help='Enable external sends and delivery queries.')

    def handle(self, *args, **options):
        if options['send']:
            if not settings.SMS_API_KEY:
                raise CommandError('SMS_API_KEY is not configured.')
            refresh_deliveries()
        now = timezone.localtime()
        if now.hour < settings.SMS_REMINDER_HOUR:
            self.stdout.write('Before configured reminder hour; reminders skipped.')
            return
        today = jdatetime.date.fromgregorian(date=now.date())
        # Reuse the live FIFO settlement calculation, not raw Ghest.PayPrice.
        schedule = payment_schedule(SimpleNamespace(utitle='system', uname=''), as_of=today)
        grouped = defaultdict(list)
        for row in schedule['rows']:
            if row['remaining'] > 0 and row['days'] in (0,7):
                grouped[(row['factor_id'],row['date'],row['days'])].append(row)
        # Factor balance covers all still-unpaid installments, not just this trigger date.
        balances = defaultdict(lambda:Decimal(0))
        for row in schedule['rows']:
            balances[row['factor_id']] += row['remaining']
        customers = {}
        for batch in guid_batches(rows[0]['customer_id'] for rows in grouped.values()):
            customers.update({guid(c.gcustomerid):c for c in Tblcustomer.objects.using('plus').filter(gcustomerid__in=batch)})
        fa=lambda value:str(value).translate(str.maketrans('0123456789','۰۱۲۳۴۵۶۷۸۹'))
        count=0
        for (factor,date,days),rows in grouped.items():
            row=rows[0];customer=customers.get(row['customer_id'])
            if customer is None:
                continue
            try:
                mobile=mobile_number(customer.mobile)
            except ValueError:
                continue
            key=f'due:{factor}:{date}:{days}'
            amount=fa(f"{int(balances[factor]):,}")
            if days==7:
                text=f'{customer.custname}\n\n۷ روز تا موعد تسویه فاکتور {fa(row["factor_no"])} به مبلغ {amount} ریال مانده است.'
            else:
                text=f'{customer.custname}\n\nامروز موعد تسویه فاکتور {fa(row["factor_no"])} به مبلغ مانده {amount} ریال است.'
            if options['send']:
                send_tracked(key,'due',customer,factor,mobile,text)
            count+=1
        self.stdout.write(f'{count} eligible reminder events evaluated; live={options["send"]}.')
