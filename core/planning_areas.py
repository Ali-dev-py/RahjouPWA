"""Visitor-assigned customer/area scope for planning bulk selection."""
from django.db.models import Q
from django.db.models.functions import Lower
from .models import Tblcustomer, Visitortocustomer, Areageography


def visitor_customers(visitor):
    assigned = Visitortocustomer.objects.using('plus').filter(
        gvisitorid__iexact=str(visitor.gvisitorid)).order_by().annotate(customer_key=Lower('gcustomerid')).values('customer_key')
    return Tblcustomer.objects.using('plus').filter(custtypecode__in=[1, 2]).filter(
        Q(deleteddate__isnull=True) | Q(deleteddate='')).annotate(
        customer_key=Lower('gcustomerid')).filter(customer_key__in=assigned)


def visitor_areas(visitor):
    areas = visitor_customers(visitor).order_by().annotate(area_key=Lower('gareageoghrafiid')).values('area_key')
    return Areageography.objects.using('plus').annotate(area_key=Lower('gareageographyid')).filter(area_key__in=areas).order_by('name')
