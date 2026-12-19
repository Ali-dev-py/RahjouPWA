"""Read-only warehouse balances; no stock quantities are persisted here."""
from decimal import Decimal
from django.db.models import Sum
from .income_report import guid, guid_batches, financial_precision
from .inventory import FINANCIAL_YEAR
from .models import Sanadkala, Tblkala


@financial_precision
def warehouse_balances(inventory):
    totals = {}
    for row in (Sanadkala.objects.using('plus')
                .filter(ginvid__in=[guid(inventory.ginvid), guid(inventory.ginvid).upper()],
                        financialyear=FINANCIAL_YEAR)
                .order_by().values('gkalaid')
                .annotate(incoming=Sum('varede'), outgoing=Sum('sadere'))):
        key = guid(row['gkalaid'])
        if not key:
            continue
        # Merge case variants too when the test/deployment collation is case-sensitive.
        totals[key] = totals.get(key, Decimal(0)) + (row['incoming'] or Decimal(0)) - (row['outgoing'] or Decimal(0))
    products = {}
    for chunk in guid_batches(totals):
        for product in Tblkala.objects.using('plus').filter(gkalaid__in=chunk):
            products[guid(product.gkalaid)] = product
    rows = []
    for key, amount in totals.items():
        product = products.get(key)
        rows.append(dict(id=key, name=product.kalaname if product else 'کالای نامشخص',
                         code=product.kalano if product else '', unit=product.vahed1 if product else '',
                         amount=amount))
    return sorted(rows, key=lambda row: (row['name'] or '', row['code'] or '', row['id']))


@financial_precision
def reserved_balances(inventory):
    """Sum request quantities for the selected warehouse and exact status codes 1/2."""
    from django.db.models.functions import Lower
    from .models import Salerequestmaster, Salerequestdetail

    masters = Salerequestmaster.objects.using('plus').filter(
        ginvid__iexact=str(inventory.ginvid), salerequeststatuscode__in=(1, 2)
    ).order_by().annotate(master_guid=Lower('gsalerequestmasterid')).values('master_guid')
    # Use the GUID relationship exactly, with one subquery rather than a large
    # application-side IN list. Normalize case for case-sensitive databases too.
    details = Salerequestdetail.objects.using('plus').annotate(
        master_guid=Lower('gsalerequestmasterid')
    ).filter(master_guid__in=masters)
    totals = {}
    for row in details.order_by().values('gkalaid').annotate(amount=Sum('quantity')):
        key = guid(row['gkalaid'])
        if key:
            totals[key] = totals.get(key, Decimal(0)) + (row['amount'] or Decimal(0))
    products = {}
    for batch in guid_batches(totals):
        products.update({guid(p.gkalaid): p.kalaname for p in Tblkala.objects.using('plus').filter(gkalaid__in=batch)})
    return sorted([dict(name=products.get(key, 'کالای نامشخص'), amount=amount)
                   for key, amount in totals.items()], key=lambda row: row['name'] or '')
