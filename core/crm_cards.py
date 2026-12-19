"""Batched display metadata for CRM customer lists (never loads voice data)."""
from django.db.models import Max
from .models import Areageography, Visitreports
from .income_report import guid, guid_batches


def decorate_customers(customers):
    customers = list(customers)
    areas = {}
    for batch in guid_batches({c.gareageoghrafiid for c in customers}):
        areas.update({guid(a.gareageographyid): a.name for a in
                      Areageography.objects.using('plus').filter(gareageographyid__in=batch)})
    dates = {}
    for batch in guid_batches({c.gcustomerid for c in customers}):
        for row in Visitreports.objects.using('plus').filter(gcustomerid__in=batch).values('gcustomerid').annotate(last_date=Max('visitdate')):
            key = guid(row['gcustomerid'])
            dates[key] = max(dates.get(key, ''), row['last_date'] or '')
    for customer in customers:
        customer.crm_area = areas.get(guid(customer.gareageoghrafiid), '')
        customer.crm_last_visit = dates.get(guid(customer.gcustomerid), '')
    return customers
