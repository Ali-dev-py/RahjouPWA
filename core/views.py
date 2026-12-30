import io
import logging
import os
import re
import uuid
import json
import jdatetime
import base64
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.conf import settings
from urllib.parse import quote
from django.contrib.staticfiles import finders
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import DecimalField, F, Sum, Value, Q, Max
from django.db.models.functions import Coalesce
from django.shortcuts import redirect, render, get_object_or_404
from django.db import DatabaseError, connections, transaction
from django.test.testcases import DatabaseOperationForbidden
from django.urls import reverse
from django.http import FileResponse, HttpRequest, HttpResponse, Http404, JsonResponse
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils import timezone
from django.core.paginator import Paginator
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django.views import View
from django.views.generic import TemplateView
from django.template.loader import render_to_string

from .models import *
from .transaction_styling import void_payment, cancelled_factor_status
from .visitor_assignment import is_visitor, resolve_visitor
from .inventory import (inventory_allowed, today_string, live_receipts, can_modify,
                        validate_payload, save_receipt, delete_receipt, receipt_lookups)
from .income_report import guid, variants, guid_batches

logger = logging.getLogger(__name__)


def _name_key(value):
    return " ".join(str(value or "").replace("ي", "ی").replace("ك", "ک").split())


def _area_rows():
    try:
        return list(Areageography.objects.using("plus").all().order_by("name"))
    except (DatabaseError, DatabaseOperationForbidden):
        return []


def _area_map():
    return {_clean_guid_str(a.gareageographyid).lower(): a.name for a in _area_rows()}


def _customer_areas(customers):
    areas = _area_map()
    if not areas:
        return {}
    return {
        _clean_guid_str(c.gcustomerid).lower(): (
            _clean_guid_str(getattr(c, "gareageoghrafiid", None)).lower(),
            areas.get(_clean_guid_str(getattr(c, "gareageoghrafiid", None)).lower(), "بدون منطقه"),
        )
        for c in customers.all()
    }


def _document_branch_options():
    """Branch labels are metadata; selected branch matching never bypasses row scope."""
    try:
        return [
            {"id": _clean_guid_str(branch.gbranchid).lower(), "name": branch.branchname}
            for branch in Branches.objects.using("plus").all().order_by("branchname")
            if branch.gbranchid
        ]
    except (DatabaseError, DatabaseOperationForbidden):
        return []


def _document_filters(request, context, key, limit=150, include_unbranched_openings=False):
    rows = context[key]
    context["area_options"] = sorted(
        {r["area_id"]: r["area_name"] for r in rows if r["area_id"]}.items(),
        key=lambda item: item[1],
    )
    context["visitor_options"] = sorted({r["visitor_name"] for r in rows})
    area = _clean_guid_str(request.GET.get("area", "")).lower()
    visitor = request.GET.get("visitor", "")
    branch = _clean_guid_str(request.GET.get("branch", "")).lower()
    context["branch_options"] = _document_branch_options()
    context["selected_branch"] = branch
    context["selected_area"] = area
    context["selected_visitor"] = visitor
    context[key] = [r for r in rows if (not area or r["area_id"] == area)
                    and (not visitor or r["visitor_name"] == visitor)
                    and (not branch or r.get("branch_id", "") == branch
                         or (include_unbranched_openings and r.get("is_opening")
                             and not r.get("branch_id")))][:limit]


# MIXINS
class PlusLoginRequiredMixin:
    """Ensures user is authenticated and attaches the full TuaUser model instance to request.plus_user"""

    def dispatch(self, request, *args, **kwargs):
        user_gucode = request.session.get("user_id")

        if not user_gucode:
            login_url = reverse("core:login")
            # Avoid loop if current path is already login
            if request.path == login_url:
                return super().dispatch(request, *args, **kwargs)
            return redirect(f"{login_url}?next={request.path}")

        # Fetch the complete user object from 'plus' database
        user = (
            TuaUser.objects.using("plus")
            .filter(gucode=user_gucode, uactive=True)
            .first()
        )

        if not user:
            request.session.flush()
            return redirect("core:login")

        # Attach the full TuaUser object to the request
        request.plus_user = user
        if is_visitor(user):
            # A hidden filter must not remain active through a bookmarked/tampered URL.
            query = request.GET.copy()
            query.pop('visitor', None)
            request.GET = query
            if getattr(self, 'automatic_visitor_assignment', False):
                visitor = resolve_visitor(user)
                request.automatic_visitor = visitor
                if visitor is None:
                    request.automatic_visitor_error = 'نام کاربری شما با یک ویزیتور فعال و یکتا مطابقت ندارد؛ با مدیر تماس بگیرید.'
                    if request.method == 'POST':
                        raise PermissionDenied(request.automatic_visitor_error)
                if request.method == 'POST':
                    data = request.POST.copy()
                    data['visitor_id'] = str(visitor.gvisitorid)
                    request.POST = data
        return super().dispatch(request, *args, **kwargs)

    def _visitor_customer_ids(self):
        """None means unrestricted; an empty list denies all customer/document rows.

        Resolve from the authenticated DB user, never from submitted filter values.
        Database failures intentionally propagate rather than granting access.
        """
        request = self.request
        if hasattr(request, "_visitor_customer_ids"):
            return request._visitor_customer_ids
        user = getattr(request, "plus_user", None)
        if _name_key(getattr(user, "utitle", "")) != "ویزیتور":
            return None
        name = _name_key(getattr(user, "uname", ""))
        visitors = [v.gvisitorid for v in ViewAllvisitors.objects.using("plus").all()
                    if name and _name_key(v.vizitorname) == name]
        ids = list(Visitortocustomer.objects.using("plus").filter(
            gvisitorid__in=_guid_case_variants(visitors)
        ).values_list("gcustomerid", flat=True)) if visitors else []
        request._visitor_customer_ids = _guid_case_variants(ids)
        return request._visitor_customer_ids

    def _customers(self, include_prospects=False):
        qs = Tblcustomer.objects.using("plus")
        if not include_prospects:
            qs = qs.filter(custtypecode=2)
        ids = self._visitor_customer_ids()
        return qs if ids is None else qs.filter(gcustomerid__in=ids)

    def _documents(self, model):
        qs = model.objects.using("plus")
        ids = self._visitor_customer_ids()
        return qs if ids is None else qs.filter(gcustomerid__in=ids)

    def get_context_data(self, **kwargs):
        """Automatically pass current_user to all template contexts"""
        context = super().get_context_data(**kwargs)
        context["current_user"] = getattr(self.request, "plus_user", None)
        return context


# CBV VIEWS
class SplashView(TemplateView):
    template_name = "core/splash.html"


class LoginView(View):
    template_name = "core/login.html"

    def get(self, request, *args, **kwargs):
        # If user is already logged in, redirect to dashboard
        if request.session.get("user_id"):
            return redirect("core:dashboard")
        return render(request, self.template_name)

    def post(self, request, *args, **kwargs):
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()

        if not username or not password:
            messages.error(request, "لطفاً نام کاربری و رمز عبور را وارد کنید.")
            return render(
                request, self.template_name, {"entered_username": username}
            )

        # Query TuaUser on 'plus' database
        user = (
            TuaUser.objects.using("plus")
            .filter(uid=username, uactive=True)
            .first()
        )

        # Check credentials (uid and pluspass)
        if user and user.pluspass == password:
            # Store essential user data in the session
            request.session["user_id"] = str(user.gucode)
            request.session["user_uid"] = user.uid
            request.session["user_name"] = (
                user.uname or user.utitle or user.uid
            )
            request.session["is_admin"] = bool(user.isadmin)

            # Redirect to 'next' url or dashboard
            next_url = request.GET.get("next") or "core:dashboard"
            return redirect(next_url)
        else:
            messages.error(request, "نام کاربری یا رمز عبور اشتباه است.")
            return render(
                request, self.template_name, {"entered_username": username}
            )


class LogoutView(PlusLoginRequiredMixin, View):

    def get(self, request, *args, **kwargs):
        request.session.flush()  # Clear all session data
        return redirect("core:login")


class SalesHomeView(PlusLoginRequiredMixin, TemplateView):
    template_name = 'core/sales_home.html'


class DashboardView(PlusLoginRequiredMixin, TemplateView):
    """Compact home overview; filters and factor breakdown live on income_report."""
    template_name = "core/dashboard.html"

    def get_context_data(self, **kwargs):
        from .income_report import report_period, build_report
        context = super().get_context_data(**kwargs)
        _, start, end = report_period({})
        context.update(start=start, end=end)
        context['income_report_url'] = reverse('core:income_report') + '?period=month'
        try:
            report = build_report(self.request.plus_user, start, end)
            context.update(report_total=report['report_total'], factor_count=report['factor_count'])
        except DatabaseError:
            context['report_error'] = "دریافت خلاصه فروش ممکن نشد. لطفاً دوباره تلاش کنید."
        try:
            context['recent_activities'] = self._load_recent_activities()
            context['followup_page'] = self.followup_page
        except DatabaseError:
            context['activity_error'] = "دریافت درخواست‌های در حال پیگیری ممکن نشد."
            context['recent_activities'] = []
        return context

    def _load_recent_activities(self):
        statuses = {s.salerequeststatuscode: s.salerequeststatusname
                    for s in Salerequeststatus.objects.using('plus').all()}
        followup_codes = [code for code, name in statuses.items()
                          if _normalize_persian_status_text(name) in ('درحالپیگیری', 'پیگیری')]
        # Status 8 is the existing legacy follow-up code used by request workflows.
        if 8 not in followup_codes:
            followup_codes.append(8)
        requests = self._documents(Salerequestmaster).filter(
            salerequeststatuscode__in=followup_codes
        ).order_by('-salerequestdate', '-salerequestno', '-salerequestmasterid')
        self.followup_page = Paginator(requests, 10).get_page(self.request.GET.get('requests_page'))
        masters = list(self.followup_page.object_list)
        if not masters:
            return []
        customer_ids = _guid_case_variants(m.gcustomerid for m in masters)
        customers = self._customers().filter(gcustomerid__in=customer_ids) if customer_ids else []
        customers = list(customers)
        customer_names = {_clean_guid_str(c.gcustomerid).lower(): c.custname for c in customers}
        area_names = _area_map()
        customer_regions = {_clean_guid_str(c.gcustomerid).lower(): area_names.get(
            _clean_guid_str(getattr(c, 'gareageoghrafiid', None)).lower(), 'بدون منطقه'
        ) for c in customers}
        visitors = _resolve_sale_request_visitors(masters)
        totals_by_guid, totals_by_int = _batch_sale_request_totals(masters)
        activities = []
        for master in masters:
            key = _clean_guid_str(master.gsalerequestmasterid).lower()
            status_name = statuses.get(master.salerequeststatuscode, 'ثبت شده')
            activities.append({
                'id': master.gsalerequestmasterid,
                'sale_request_no': master.salerequestno,
                'number': master.salerequestno,
                'area_name': customer_regions.get(_clean_guid_str(master.gcustomerid).lower(), 'بدون منطقه'),
                'date': master.salerequestdate or master.createddate or '-',
                'customer_name': customer_names.get(_clean_guid_str(master.gcustomerid).lower()) or master.requestman or 'مشتری نامشخص',
                'visitor_name': visitors.get(key) or 'بدون ویزیتور',
                'total_amount': totals_by_guid.get(key, totals_by_int.get(master.salerequestmasterid, 0)),
                'status_name': status_name,
                **get_status_style(status_name),
            })
        return activities


class DashboardDuesSummaryView(PlusLoginRequiredMixin, View):
    """Load the small, user-scoped dues payload independently of dashboard HTML."""
    def get(self, request):
        from .payment_dues import cached_due_summary
        from decimal import ROUND_HALF_UP
        try:
            summary = cached_due_summary(request.plus_user)
            response = JsonResponse({
                'due_total': str(summary['due_total'].quantize(Decimal('1'), rounding=ROUND_HALF_UP)),
                'unpaid_factor_count': summary['unpaid_factor_count'],
            })
        except DatabaseError:
            logger.exception('Dashboard dues summary unavailable')
            response = JsonResponse({'error': 'دریافت خلاصه سررسید ممکن نشد.'}, status=503)
        response['Cache-Control'] = 'private, no-store'
        return response


class IncomeReportView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/income_report.html"

    def get_context_data(self, **kwargs):
        from .income_report import report_period, build_report
        from django.core.paginator import Paginator
        from urllib.parse import urlencode

        context = super().get_context_data(**kwargs)
        context["period"] = self.request.GET.get("period", "month")
        context["start"] = self.request.GET.get("start", "")
        context["end"] = self.request.GET.get("end", "")
        context["is_visitor_report"] = _name_key(getattr(self.request.plus_user, "utitle", "")) == "ویزیتور"
        try:
            period, start, end = report_period(self.request.GET)
            context.update(period=period, start=start, end=end)
            report = build_report(self.request.plus_user, start, end, self.request.GET.get("visitor", ""))
            # Factor detail/PDF permissions remain customer-scoped. Avoid dead links
            # when historical factor attribution differs from current assignment.
            allowed_customers = self._visitor_customer_ids() if report['is_visitor_report'] else None
            allowed_keys = {_clean_guid_str(c).lower() for c in allowed_customers or []}
            for row in report['report_rows']:
                row['can_open'] = allowed_customers is None or row['customer_id'] in allowed_keys
            paginator = Paginator(report.pop('report_rows'), 20)
            context.update(report)
            context['report_page'] = paginator.get_page(self.request.GET.get('page'))
            page_customers = _guid_case_variants(row['customer_id'] for row in context['report_page'])
            page_regions = _customer_areas(Tblcustomer.objects.using('plus').filter(gcustomerid__in=page_customers)) if page_customers else {}
            for row in context['report_page']:
                row['area_name'] = page_regions.get(row['customer_id'], ('', 'بدون منطقه'))[1]
            context['report_query'] = urlencode({'period': period, 'start': start, 'end': end,
                                               'visitor': report['selected_report_visitor']})
        except ValueError as exc:
            context['report_error'] = str(exc)
        except DatabaseError:
            context['report_error'] = "دریافت گزارش ممکن نشد. لطفاً دوباره تلاش کنید."
        return context


class IncomeReportPDFView(PlusLoginRequiredMixin, View):
    def get(self, request):
        from .income_report import report_period, build_report
        try:
            period, start, end = report_period(request.GET)
            report = build_report(request.plus_user, start, end, request.GET.get('visitor', ''))
            report.update(start=start, end=end, period=period)
            selected = report['selected_report_visitor']
            report['selection_name'] = ('پورسانت من' if report['is_visitor_report'] else
                'بدون ویزیتور' if selected == 'unassigned' else
                next((v['name'] for v in report['report_visitors'] if v['id'] == selected), 'همه ویزیتورها'))
            response = render(request, 'core/income_report_pdf.html', report)
        except ValueError as exc:
            response = HttpResponse(str(exc), status=400)
        except DatabaseError:
            response = HttpResponse('دریافت گزارش ممکن نشد. لطفاً دوباره تلاش کنید.', status=503)
        response['Cache-Control'] = 'private, no-store'
        response['Vary'] = 'Cookie'
        return response



class CustomersView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/customers.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Query Tblsanadrad directly without the sanad_qs filter conditions
        balances = (
            Tblsanadrad.objects.using("plus")
            .values("gsubdetailid")
            .annotate(
                total_debit=Sum("debit"),
                total_credit=Sum("credit"),
            )
        )

        balance_map = {}
        for row in balances:
            raw_gid = row["gsubdetailid"]
            if raw_gid:
                gid = str(raw_gid).strip().lower()
                debit = row["total_debit"] or 0
                credit = row["total_credit"] or 0
                balance_map[gid] = debit - credit

        customers = list(
            self._customers()
            .filter(custtypecode=2)
            .order_by("custname")
        )

        from .customer_geography import customer_geography
        province_rows, city_rows = _load_provinces_and_cities_for_form()
        province_options, city_options = customer_geography(customers, province_rows, city_rows)
        selected_province = _clean_guid_str(self.request.GET.get('province', 'all')).lower() or 'all'
        selected_city = _clean_guid_str(self.request.GET.get('city', 'all')).lower() or 'all'
        if selected_province not in {row['id'] for row in province_options}:
            selected_province = 'all'
        eligible_cities = {row['id'] for row in city_options
                           if selected_province == 'all' or row['province'] == selected_province}
        if selected_city not in eligible_cities:
            selected_city = 'all'
        context.update(province_options=province_options, city_options=city_options,
                       selected_province=selected_province, selected_city=selected_city)

        # Batch map GCustomerID -> GVisitorID via Visitortocustomer (No N+1)
        visitor_links = (
            Visitortocustomer.objects.using("plus")
            .filter(gcustomerid__isnull=False, gvisitorid__isnull=False)
            .values("gcustomerid", "gvisitorid")
        )
        customer_to_visitor_map = {}
        for link in visitor_links:
            raw_cust_gid = link.get("gcustomerid")
            raw_vis_gid = link.get("gvisitorid")
            if raw_cust_gid and raw_vis_gid:
                cust_key = str(raw_cust_gid).strip().lower()
                vis_key = str(raw_vis_gid).strip().lower()
                if cust_key and vis_key:
                    customer_to_visitor_map[cust_key] = vis_key

        # Batch map GVisitorID -> Visitor Name via ViewAllvisitors (No N+1)
        visitor_rows = ViewAllvisitors.objects.using("plus").values(
            "gvisitorid", "vizitorname", "personname", "active"
        )
        visitor_name_map = {}
        active_visitor_keys = set()
        for v in visitor_rows:
            raw_vis_gid = v.get("gvisitorid")
            if raw_vis_gid:
                vis_key = str(raw_vis_gid).strip().lower()
                v_name = (
                    v.get("vizitorname") or v.get("personname") or ""
                ).strip()
                if vis_key and v_name:
                    if vis_key not in visitor_name_map:
                        visitor_name_map[vis_key] = v_name
                    if v.get("active") is not False:
                        active_visitor_keys.add(vis_key)

        statuses = [
            {"code": "debtor", "name": "بدهکار"},
            {"code": "creditor", "name": "بستانکار"},
            {"code": "settled", "name": "تسویه"},
        ]
        status_alias_map = {
            "all": "all",
            "debtor": "debtor",
            "creditor": "creditor",
            "settled": "settled",
            "بدهکار": "debtor",
            "بستانکار": "creditor",
            "تسویه": "settled",
        }
        raw_status = self.request.GET.get("status", "all").strip()
        current_status = status_alias_map.get(raw_status, "all")

        assigned_visitor_keys = set()
        for idx, customer in enumerate(customers):
            customer.name_rank = idx
            raw_edit_pk = getattr(customer, "gcustomerid", None) or getattr(
                customer, "customerid", ""
            )
            customer.edit_pk = str(raw_edit_pk).strip()
            if customer.gsubdetailid:
                cust_gid = str(customer.gsubdetailid).strip().lower()
                customer.hesab = balance_map.get(cust_gid, 0)
            else:
                customer.hesab = 0
            customer.hesab_raw = str(customer.hesab)

            if customer.hesab > 0:
                customer.status_code = "debtor"
                customer.status_name = "بدهکار"
            elif customer.hesab < 0:
                customer.status_code = "creditor"
                customer.status_name = "بستانکار"
            else:
                customer.status_code = "settled"
                customer.status_name = "تسویه"

            resolved_visitor_name = ""
            resolved_visitor_code = "none"
            if getattr(customer, "gcustomerid", None):
                cust_id_key = str(customer.gcustomerid).strip().lower()
                linked_vis_key = customer_to_visitor_map.get(cust_id_key)
                if linked_vis_key and linked_vis_key in visitor_name_map:
                    resolved_visitor_name = visitor_name_map[linked_vis_key]
                    resolved_visitor_code = linked_vis_key
                    assigned_visitor_keys.add(linked_vis_key)

            customer.has_visitor = bool(resolved_visitor_name)
            customer.visitor_code = resolved_visitor_code
            customer.visitor_name = resolved_visitor_name or "بدون ویزیتور"

        ordering_options = [
            {"code": "name", "name": "بر اساس نام"},
            {"code": "debt_desc", "name": "بیشترین بدهی"},
            {"code": "debt_asc", "name": "کمترین بدهی"},
        ]
        order_alias_map = {
            "name": "name",
            "default": "name",
            "custname": "name",
            "بر اساس نام": "name",
            "debt_desc": "debt_desc",
            "debt": "debt_desc",
            "-debt": "debt_desc",
            "-hesab": "debt_desc",
            "بیشترین بدهی": "debt_desc",
            "debt_asc": "debt_asc",
            "+debt": "debt_asc",
            "hesab": "debt_asc",
            "کمترین بدهی": "debt_asc",
        }
        raw_order = (
            self.request.GET.get("order")
            or self.request.GET.get("sort")
            or "name"
        ).strip()
        current_order = order_alias_map.get(
            raw_order, order_alias_map.get(raw_order.lower(), "name")
        )

        if current_order == "debt_desc":
            customers.sort(key=lambda c: (-c.hesab, c.name_rank))
        elif current_order == "debt_asc":
            customers.sort(key=lambda c: (c.hesab, c.name_rank))

        filterable_visitor_keys = active_visitor_keys | assigned_visitor_keys
        visitors = sorted(
            [
                {"code": vis_key, "name": visitor_name_map[vis_key]}
                for vis_key in filterable_visitor_keys
                if vis_key in visitor_name_map
            ],
            key=lambda item: item["name"],
        )

        visitor_alias_map = {
            "all": "all",
            "none": "none",
            "بدون ویزیتور": "none",
        }
        for vis_item in visitors:
            visitor_alias_map[vis_item["code"]] = vis_item["code"]
            visitor_alias_map[vis_item["name"]] = vis_item["code"]

        raw_visitor = self.request.GET.get("visitor", "all").strip()
        current_visitor = visitor_alias_map.get(
            raw_visitor, visitor_alias_map.get(raw_visitor.lower(), "all")
        )

        for customer in customers:
            matches_status = (
                current_status == "all"
                or customer.status_code == current_status
            )
            matches_visitor = (
                current_visitor == "all"
                or customer.visitor_code == current_visitor
            )
            customer.is_initially_visible = (matches_status and matches_visitor
                                             and (selected_province == 'all' or customer.province_key == selected_province)
                                             and (selected_city == 'all' or customer.city_key == selected_city))

        visible_customers_count = sum(
            1 for c in customers if c.is_initially_visible
        )

        context["customers"] = customers
        context["statuses"] = statuses
        context["current_status"] = current_status
        context["visitors"] = visitors
        context["current_visitor"] = current_visitor
        context["ordering_options"] = ordering_options
        context["current_order"] = current_order
        context["visible_customers_count"] = visible_customers_count
        return context


CUSTOMER_COMPANY_GID = "3BBE4300-11CF-42B9-919F-87642C174264"
CUSTOMER_DETAIL_GID = "29DC434A-28AC-4602-B3BC-3972C76CC266"
CUSTOMER_SUBDETAIL_DESCRIPTION = "تعریف مشتری"
DEFAULT_TEHRAN_NAME = "تهران"
DEFAULT_FALLBACK_PROVINCE_GID = "ECB49B7B-30FC-472C-A1AA-45E00F329135"
DEFAULT_FALLBACK_CITY_GID = "A8218140-B1D0-42DB-B4AD-1D5EAF501EC2"

_CUSTOMER_DIGIT_MAP = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def _normalize_ascii_digits(raw_value):
    return str(raw_value or "").strip().translate(_CUSTOMER_DIGIT_MAP)


def _normalize_persian_text(raw_value):
    if raw_value is None:
        return ""
    text = (
        str(raw_value)
        .replace("\u064a", "\u06cc")
        .replace("\u0643", "\u06a9")
        .replace("\u200c", " ")
    )
    return " ".join(text.split())


def _clean_guid_str(raw_value):
    if raw_value is None:
        return ""
    return str(raw_value).strip().strip("{}")


def _load_provinces_and_cities_for_form():
    """Load Province and Cities lookup lists from 'plus' via Django ORM models.

    Note: GProvinceID and GCitiesID are SQL Server `uniqueidentifier` columns,
    so never compare them to '' in SQL (e.g. `.exclude(gprovinceid="")`), which
    raises SQL Server error 8169; filter empty strings in Python instead.
    """
    provinces = []
    cities = []
    try:
        prov_qs = (
            Province.objects.using("plus")
            .values("gprovinceid", "provincename")
            .order_by("provincename")
        )
        seen_provinces = set()
        for row in prov_qs:
            if not isinstance(row, dict):
                continue
            gid = _clean_guid_str(row.get("gprovinceid"))
            name = str(row.get("provincename") or "").strip()
            key = gid.lower()
            if not gid or not name or key in seen_provinces:
                continue
            seen_provinces.add(key)
            provinces.append({"id": gid, "name": name})
    except (DatabaseError, DatabaseOperationForbidden):
        provinces = []

    try:
        city_qs = (
            Cities.objects.using("plus")
            .values("gcitiesid", "citynamefarsi", "citynamelatin", "gprovinceid")
            .order_by("citynamefarsi")
        )
        seen_cities = set()
        for row in city_qs:
            if not isinstance(row, dict):
                continue
            gid = _clean_guid_str(row.get("gcitiesid"))
            name = str(
                row.get("citynamefarsi") or row.get("citynamelatin") or ""
            ).strip()
            prov_gid = _clean_guid_str(row.get("gprovinceid"))
            key = gid.lower()
            if not gid or not name or key in seen_cities:
                continue
            seen_cities.add(key)
            cities.append(
                {
                    "id": gid,
                    "name": name,
                    "province_id": prov_gid,
                }
            )
    except (DatabaseError, DatabaseOperationForbidden):
        cities = []

    return provinces, cities


def _find_default_province_id(provinces):
    """Resolve GProvinceID for 'تهران' (with Persian/Arabic character normalization)."""
    if not provinces:
        return DEFAULT_FALLBACK_PROVINCE_GID

    target = _normalize_persian_text(DEFAULT_TEHRAN_NAME)
    for prov in provinces:
        if _normalize_persian_text(prov["name"]) == target:
            return prov["id"]
    for prov in provinces:
        if target in _normalize_persian_text(prov["name"]):
            return prov["id"]
    return provinces[0]["id"]


def _find_default_city_id_for_province(
    cities, province_id, preferred_name=DEFAULT_TEHRAN_NAME
):
    """Resolve GCitiesID within the given GProvinceID, preferring 'تهران'."""
    if not cities:
        return DEFAULT_FALLBACK_CITY_GID

    prov_low = str(province_id or "").strip().lower()
    scoped = [
        c
        for c in cities
        if str(c.get("province_id") or "").strip().lower() == prov_low
    ]
    if not scoped:
        return ""

    target = _normalize_persian_text(preferred_name)
    if target:
        for city in scoped:
            if _normalize_persian_text(city["name"]) == target:
                return city["id"]
        for city in scoped:
            if target in _normalize_persian_text(city["name"]):
                return city["id"]
    return scoped[0]["id"]


def _load_active_visitors_for_customer_form():
    """Load deduplicated active visitors from ViewAllvisitors for customer assignment."""
    visitors_list = []
    try:
        qs = (
            ViewAllvisitors.objects.using("plus")
            .filter(Q(active=True) | Q(active__isnull=True))
            .values("gvisitorid", "vizitorname", "personname", "vizitorcode")
            .order_by("vizitorname", "personname")
        )
        seen = set()
        for v in qs:
            if not isinstance(v, dict):
                continue
            raw_gid = str(v.get("gvisitorid") or "").strip()
            key = raw_gid.lower()
            if not raw_gid or key in seen:
                continue
            seen.add(key)
            visitors_list.append(
                {
                    "id": raw_gid,
                    "name": (
                        v.get("vizitorname") or v.get("personname") or "بدون نام"
                    ).strip(),
                    "code": str(v.get("vizitorcode") or "").strip(),
                }
            )
    except (DatabaseError, DatabaseOperationForbidden):
        return []
    return visitors_list


def _load_blocked_subdetail_codes():
    """Fetch existing SubDetailCode values from Tblsubdetailgroup to prevent unique collisions."""
    blocked = set()
    try:
        codes = (
            Tblsubdetailgroup.objects.using("plus")
            .exclude(subdetailcode__isnull=True)
            .exclude(subdetailcode="")
            .values_list("subdetailcode", flat=True)
        )
        for code in codes:
            if isinstance(code, (str, int)):
                clean = _normalize_ascii_digits(code)
                if clean:
                    blocked.add(clean)
    except (DatabaseError, DatabaseOperationForbidden):
        pass
    return blocked


def _calculate_next_custno(existing_custnos, blocked_codes=None):
    """Compute the next available CustNo strictly below 1900."""
    blocked_codes = blocked_codes or set()
    used_ints = set()
    max_custno = 0
    for val in existing_custnos:
        clean_val = _normalize_ascii_digits(val)
        if clean_val.isdigit():
            num = int(clean_val)
            used_ints.add(num)
            if 0 < num < 1900 and num > max_custno:
                max_custno = num

    start_probe = (max_custno + 1) if max_custno > 0 else 1
    candidate_int = None
    for probe in range(start_probe, 1900):
        if probe not in used_ints and str(probe) not in blocked_codes:
            candidate_int = probe
            break

    if candidate_int is None:
        for probe in range(1899, 0, -1):
            if probe not in used_ints and str(probe) not in blocked_codes:
                candidate_int = probe
                break

    if candidate_int is None or candidate_int >= 1900:
        return None
    return str(candidate_int)


def _is_sqlserver_identity_column(table_name, column_name):
    """Check whether a SQL Server column has the IDENTITY property."""
    try:
        conn = connections["plus"]
        if conn.vendor == "sqlite":
            return False
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT ISNULL(COLUMNPROPERTY(OBJECT_ID(%s), %s, 'IsIdentity'), 0)",
                [table_name, column_name],
            )
            row = cursor.fetchone()
            return bool(row and row[0] == 1)
    except (DatabaseError, DatabaseOperationForbidden, Exception):
        return False


def _create_customer_subdetail_group_record(gsubdetailid, custno, custname):
    """
    Insert the accounting SubDetail record in Tblsubdetailgroup first:
    - detailid: None (first field left null)
    - subdetailid: next integer ID
    - subdetailname: customer name
    - description: 'تعریف مشتری'
    - status: '1'
    - subdetailcode: custno
    - gdetailid: '29DC434A-28AC-4602-B3BC-3972C76CC266'
    - gcompanyid: '3BBE4300-11CF-42B9-919F-87642C174264'
    - gsubdetailid: generated uniqueidentifier
    """
    agg = Tblsubdetailgroup.objects.using("plus").aggregate(
        max_id=Max("subdetailid")
    )
    raw_max = agg.get("max_id") if isinstance(agg, dict) else None
    next_subdetail_id = (
        int(raw_max) if isinstance(raw_max, int) and not isinstance(raw_max, bool) else 0
    ) + 1

    if _is_sqlserver_identity_column("tblSubDetailGroup", "SubDetailID"):
        with connections["plus"].cursor() as cursor:
            cursor.execute(
                "INSERT INTO [tblSubDetailGroup] "
                "([DetailID], [SubDetailName], [Description], [Status], [SubDetailCode], "
                "[GDetailID], [GCompanyID], [GSubDetailID]) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                [
                    None,
                    custname[:100],
                    CUSTOMER_SUBDETAIL_DESCRIPTION,
                    "1",
                    custno,
                    CUSTOMER_DETAIL_GID,
                    CUSTOMER_COMPANY_GID,
                    gsubdetailid,
                ],
            )
        return

    Tblsubdetailgroup.objects.using("plus").create(
        detailid=None,
        subdetailid=next_subdetail_id,
        subdetailname=custname[:100],
        description=CUSTOMER_SUBDETAIL_DESCRIPTION,
        status="1",
        subdetailcode=custno,
        gdetailid_id=CUSTOMER_DETAIL_GID,
        gcompanyid=CUSTOMER_COMPANY_GID,
        gsubdetailid=gsubdetailid,
    )


def _create_visitor_to_customer_record(gcustomerid, gvisitorid):
    """Insert a VisitorToCustomer link record when a visitor is selected."""
    agg = Visitortocustomer.objects.using("plus").aggregate(
        max_id=Max("visitortocustomerid")
    )
    raw_max = agg.get("max_id") if isinstance(agg, dict) else None
    next_vtc_id = (
        int(raw_max) if isinstance(raw_max, int) and not isinstance(raw_max, bool) else 0
    ) + 1
    new_gvtc_id = str(uuid.uuid4()).upper()

    if _is_sqlserver_identity_column("VisitorToCustomer", "VisitorToCustomerID"):
        with connections["plus"].cursor() as cursor:
            cursor.execute(
                "INSERT INTO [VisitorToCustomer] "
                "([GVisitorID], [GCustomerID], [GVisitorToCustomerID], [GCompanyID]) "
                "VALUES (%s, %s, %s, %s)",
                [
                    gvisitorid,
                    gcustomerid,
                    new_gvtc_id,
                    CUSTOMER_COMPANY_GID,
                ],
            )
        return

    Visitortocustomer.objects.using("plus").create(
        visitortocustomerid=next_vtc_id,
        gvisitortocustomerid=new_gvtc_id,
        gcustomerid=gcustomerid,
        gvisitorid=gvisitorid,
        gcompanyid=CUSTOMER_COMPANY_GID,
    )


class CustomerCreateView(PlusLoginRequiredMixin, View):
    crm_mode = ""
    automatic_visitor_assignment = True
    template_name = "core/customer_create.html"

    def _build_form_context(
        self, form_values=None, errors=None, provinces=None, cities=None
    ):
        form_values = form_values or {}
        groups = list(
            Customergroup.objects.using("plus").all().order_by("groupname")
        )
        visitors = _load_active_visitors_for_customer_form()
        if provinces is None or cities is None:
            provinces, cities = _load_provinces_and_cities_for_form()

        next_custno_preview = "0000" if self.crm_mode == "prospect" else ""
        if self.crm_mode != "prospect":
            try:
                existing_custnos = (
                    Tblcustomer.objects.using("plus")
                    .exclude(custno__isnull=True)
                    .exclude(custno="")
                    .values_list("custno", flat=True)
                )
                next_custno_preview = (
                    _calculate_next_custno(
                        existing_custnos,
                        blocked_codes=_load_blocked_subdetail_codes(),
                    )
                    or ""
                )
            except (DatabaseError, DatabaseOperationForbidden):
                next_custno_preview = ""

        default_province_id = _find_default_province_id(provinces)
        selected_province_id = form_values.get("gprovinceid")
        if not selected_province_id:
            selected_province_id = default_province_id

        selected_prov_obj = next(
            (
                p
                for p in provinces
                if p["id"].lower() == str(selected_province_id).strip().lower()
            ),
            None,
        )
        preferred_city_name = (
            selected_prov_obj["name"]
            if selected_prov_obj
            else DEFAULT_TEHRAN_NAME
        )

        selected_city_id = form_values.get("gcityid")
        if not selected_city_id:
            selected_city_id = _find_default_city_id_for_province(
                cities, selected_province_id, preferred_name=preferred_city_name
            )

        filtered_cities = [
            c
            for c in cities
            if str(c.get("province_id") or "").strip().lower()
            == str(selected_province_id or "").strip().lower()
        ]

        return {
            "crm_mode": self.crm_mode,
            "conversion_confirmed": self.request.POST.get("confirm_conversion") == "yes",
            "form_heading": {"prospect": "تعریف مشتری بالقوه", "promote": "تبدیل به مشتری"}.get(self.crm_mode, "ثبت مشتری جدید"),
            "form_back": "core:crm_home" if self.crm_mode else "core:customers",
            "areas": _area_rows(),
            "selected_area_id": form_values.get("area_id", ""),
            "groups": groups,
            "visitors": visitors,
            "provinces": provinces,
            "cities": cities,
            "filtered_cities": filtered_cities,
            "next_custno_preview": "0000" if self.crm_mode == "prospect" else next_custno_preview,
            "errors": errors or [],
            "custname": form_values.get("custname", ""),
            "selected_group_id": form_values.get("selected_group_id", ""),
            "selected_visitor_id": form_values.get("selected_visitor_id", ""),
            "mobile": form_values.get("mobile", ""),
            "phone": form_values.get("phone", ""),
            "address": form_values.get("address", ""),
            "selected_province_id": selected_province_id,
            "selected_city_id": selected_city_id,
        }

    def _save_customer_record(self, **values):
        if self.crm_mode == 'promote':
            customer = self.promoting_customer
            values.pop('createddate', None)
            values.pop('createdby', None)
            values.pop('credit', None)
            values.pop('debit', None)
            values.pop('registerdate', None)
            values['lastupdateddate'] = jdatetime.date.fromgregorian(date=timezone.localdate()).strftime('%Y/%m/%d')
            values['lastupdatedby'] = str(self.request.plus_user.uname or '')[:100]
            for key, value in values.items():
                setattr(customer, key, value)
            customer.save(using='plus', update_fields=list(values))
            return customer
        return Tblcustomer.objects.using('plus').create(**values)

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, self._build_form_context())

    def post(self, request, *args, **kwargs):
        custname = request.POST.get("custname", "").strip()[:100]
        selected_group_id = request.POST.get("customer_group", "").strip()
        selected_visitor_id = request.POST.get("visitor_id", "").strip()
        raw_mobile = request.POST.get("mobile", "").strip()[:100]
        raw_phone = request.POST.get("phone", "").strip()[:100]
        address = request.POST.get("address", "").strip()[:250]
        area_id = request.POST.get("area_id", "").strip()
        posted_province_id = request.POST.get("gprovinceid", "").strip()
        posted_city_id = request.POST.get("gcityid", "").strip()

        provinces, cities = _load_provinces_and_cities_for_form()

        form_values = {
            "custname": custname,
            "selected_group_id": selected_group_id,
            "selected_visitor_id": selected_visitor_id,
            "mobile": raw_mobile,
            "phone": raw_phone,
            "address": address,
            "area_id": area_id,
            "gprovinceid": posted_province_id or None,
            "gcityid": posted_city_id or None,
        }

        errors = []
        selected_area = next((a for a in _area_rows()
                              if _clean_guid_str(a.gareageographyid).lower()
                              == _clean_guid_str(area_id).lower()), None) if area_id else None
        if area_id and selected_area is None:
            errors.append("منطقه انتخاب‌شده معتبر نیست.")
        if not custname:
            errors.append("نام مشتری الزامی است.")
        if not selected_group_id:
            errors.append("انتخاب گروه مشتری الزامی است.")

        group = None
        if selected_group_id:
            try:
                group = (
                    Customergroup.objects.using("plus")
                    .filter(gcustomergroupid__iexact=selected_group_id)
                    .first()
                )
            except (DatabaseError, DatabaseOperationForbidden):
                group = None
            if not group:
                errors.append("گروه مشتری انتخاب‌شده نامعتبر است.")

        # Resolve and validate Province (GProvinceID) and City (GCitiesID)
        if provinces:
            if posted_province_id:
                matched_prov = next(
                    (
                        p
                        for p in provinces
                        if p["id"].lower() == posted_province_id.lower()
                    ),
                    None,
                )
                if not matched_prov:
                    errors.append("استان انتخاب‌شده معتبر نیست.")
                    final_province_id = posted_province_id
                    prov_name_for_default = DEFAULT_TEHRAN_NAME
                else:
                    final_province_id = matched_prov["id"]
                    prov_name_for_default = matched_prov["name"]
            else:
                final_province_id = _find_default_province_id(provinces)
                prov_name_for_default = DEFAULT_TEHRAN_NAME
        else:
            final_province_id = posted_province_id or DEFAULT_FALLBACK_PROVINCE_GID
            prov_name_for_default = DEFAULT_TEHRAN_NAME

        if cities:
            if posted_city_id:
                matched_city = next(
                    (
                        c
                        for c in cities
                        if c["id"].lower() == posted_city_id.lower()
                    ),
                    None,
                )
                if not matched_city:
                    errors.append("شهر انتخاب‌شده معتبر نیست.")
                    final_city_id = posted_city_id
                elif (
                    matched_city["province_id"]
                    and final_province_id
                    and matched_city["province_id"].lower()
                    != final_province_id.lower()
                ):
                    errors.append("شهر انتخاب‌شده با استان انتخابی مطابقت ندارد.")
                    final_city_id = posted_city_id
                else:
                    final_city_id = matched_city["id"]
            else:
                final_city_id = _find_default_city_id_for_province(
                    cities,
                    final_province_id,
                    preferred_name=prov_name_for_default,
                )
        else:
            final_city_id = posted_city_id or DEFAULT_FALLBACK_CITY_GID

        if self._visitor_customer_ids() is not None:
            allowed_visitors = [v for v in ViewAllvisitors.objects.using("plus").all()
                                if _name_key(v.vizitorname) == _name_key(request.plus_user.uname)]
            chosen = next((v for v in allowed_visitors if _clean_guid_str(v.gvisitorid).lower()
                           == _clean_guid_str(selected_visitor_id).lower()), None)
            if not chosen:
                errors.append("مشتری باید به ویزیتور جاری اختصاص داده شود.")

        valid_visitor_gid = ""
        if selected_visitor_id:
            try:
                vis_row = (
                    ViewAllvisitors.objects.using("plus")
                    .filter(gvisitorid__iexact=selected_visitor_id)
                    .values("gvisitorid")
                    .first()
                )
                if vis_row and vis_row.get("gvisitorid"):
                    valid_visitor_gid = str(vis_row["gvisitorid"]).strip()
                else:
                    errors.append("ویزیتور انتخاب‌شده معتبر نیست.")
            except (DatabaseError, DatabaseOperationForbidden):
                errors.append("خطا در بررسی اطلاعات ویزیتور انتخاب‌شده.")

        if errors:
            return render(
                request,
                self.template_name,
                self._build_form_context(
                    form_values=form_values,
                    errors=errors,
                    provinces=provinces,
                    cities=cities,
                ),
            )

        try:
            plus_user = getattr(request, "plus_user", None)
            created_by = (
                getattr(plus_user, "uname", "") if plus_user else ""
            )[:100]

            existing_custnos = (
                Tblcustomer.objects.using("plus")
                .exclude(custno__isnull=True)
                .exclude(custno="")
                .values_list("custno", flat=True)
            )
            next_custno = "0000" if self.crm_mode == "prospect" else _calculate_next_custno(
                existing_custnos, blocked_codes=_load_blocked_subdetail_codes())
            if not next_custno:
                return render(
                    request,
                    self.template_name,
                    self._build_form_context(
                        form_values=form_values,
                        errors=[
                            "کد مشتری نمی‌تواند بیشتر یا مساوی ۱۹۰۰ باشد. سقف شماره مشتری پر شده است."
                        ],
                        provinces=provinces,
                        cities=cities,
                    ),
                )

            effective_mobile = raw_mobile or raw_phone
            effective_phone = raw_phone or raw_mobile

            new_gsubdetailid = None if self.crm_mode == "prospect" else str(uuid.uuid4()).upper()
            new_gcustomerid = self.promoting_customer.gcustomerid if self.crm_mode == "promote" else str(uuid.uuid4()).upper()
            new_gc2g_id = str(uuid.uuid4()).upper()
            shamsi_date = jdatetime.date.today().strftime("%Y/%m/%d")

            with transaction.atomic(using="plus"):
                # Serialize number allocation with desktop/parallel writers on SQL Server.
                if self.crm_mode != "prospect":
                    connection = connections['plus']
                    if connection.vendor in ('microsoft', 'mssql'):
                        with connection.cursor() as cursor:
                            cursor.execute('SELECT TOP (1) [SubDetailID] FROM [tblSubDetailGroup] WITH (TABLOCKX, HOLDLOCK)')
                            cursor.fetchone()
                            cursor.execute('SELECT TOP (1) [CustomerID] FROM [tblCustomer] WITH (TABLOCKX, HOLDLOCK)')
                            cursor.fetchone()
                    if self.crm_mode == "promote":
                        locked = self._customers(include_prospects=True).select_for_update().get(pk=self.promoting_customer.pk)
                        if locked.custtypecode != 1:
                            raise ValidationError('این مشتری قبلاً تبدیل شده است؛ صفحه را تازه کنید.')
                    next_custno = _calculate_next_custno(
                        Tblcustomer.objects.using('plus').values_list('custno', flat=True),
                        blocked_codes=_load_blocked_subdetail_codes())
                    if not next_custno:
                        raise ValidationError('ظرفیت کد مشتری تکمیل شده است.')
                    _create_customer_subdetail_group_record(
                        gsubdetailid=new_gsubdetailid, custno=next_custno, custname=custname)


                # 2. Then create Tblcustomer record referencing GSubDetailID
                new_customer = self._save_customer_record(
                    custno=next_custno,
                    custname=custname,
                    customername=custname,
                    phone=effective_phone,
                    mobile=effective_mobile,
                    address=address,
                    status="1",
                    salestatus=0 if self.crm_mode == "prospect" else 1,
                    credit=0,
                    debit=0,
                    visitpriod=0,
                    custtypecode=1 if self.crm_mode == "prospect" else 2,
                    customertypecode=2,
                    customertaxtype=3,
                    gprovinceid=final_province_id,
                    gareageoghrafiid=selected_area.gareageographyid if selected_area else None,
                    gcityid=final_city_id,
                    registerdate=timezone.now(),
                    createddate=shamsi_date,
                    createdby=created_by,
                    gsubdetailid=new_gsubdetailid,
                    gcustomerid=new_gcustomerid,
                    gcompanyid=None if self.crm_mode == "prospect" else CUSTOMER_COMPANY_GID,
                    gcrmindustryid="239548F6-5780-48AA-B588-63E646DA1541" if self.crm_mode == "prospect" else getattr(getattr(self, "promoting_customer", None), "gcrmindustryid", None),
                )

                customer_int_id = getattr(new_customer, "customerid", None)
                if customer_int_id is None:
                    customer_int_id = (
                        Tblcustomer.objects.using("plus")
                        .filter(gcustomerid__iexact=new_gcustomerid)
                        .values_list("customerid", flat=True)
                        .first()
                    )

                # Keep the same customer GUID and visit history during conversion.
                if self.crm_mode == "promote":
                    Customer2Group.objects.using('plus').filter(gcustomerid__in=variants([new_gcustomerid])).delete()
                # 3. Link customer to CustomerGroup in Customer2Group
                Customer2Group.objects.using("plus").create(
                    customergroupid=group.customergroupid,
                    customerid=customer_int_id,
                    gcustomerid=new_gcustomerid,
                    gcustomergroupid=group.gcustomergroupid,
                    gcustomer2groupid=new_gc2g_id,
                    gcompanyid=CUSTOMER_COMPANY_GID,
                )

                # 4. When visitor is chosen, add record to Visitortocustomer
                if valid_visitor_gid:
                    existing_link = Visitortocustomer.objects.using('plus').filter(gcustomerid__in=variants([new_gcustomerid]))
                    if self.crm_mode == "promote" and existing_link.exists():
                        existing_link.update(gvisitorid=valid_visitor_gid)
                    else:
                        _create_visitor_to_customer_record(
                            gcustomerid=new_gcustomerid, gvisitorid=valid_visitor_gid)

            messages.success(
                request,
                f"مشتری «{custname}» با کد {next_custno} با موفقیت ثبت شد.",
                fail_silently=True,
            )
            if self.crm_mode:
                return redirect('core:crm_customer', pk=new_gcustomerid)
            return redirect("core:customers")

        except Exception as exc:
            logger.exception("Customer creation/conversion failed")
            return render(
                request,
                self.template_name,
                self._build_form_context(
                    form_values=form_values,
                    errors=exc.messages if isinstance(exc, ValidationError) else ["ثبت اطلاعات انجام نشد؛ لطفاً دوباره تلاش کنید."],
                    provinces=provinces,
                    cities=cities,
                ),
            )


class CustomerEditView(PlusLoginRequiredMixin, View):
    template_name = "core/customer_edit.html"

    def _get_customer(self, pk):
        clean_pk = str(pk or "").strip()
        if not clean_pk:
            raise Http404("مشتری مورد نظر یافت نشد.")

        customer = (
            self._customers()
            .filter(gcustomerid__iexact=clean_pk)
            .first()
        )
        if not customer and clean_pk.isdigit():
            customer = (
                self._customers()
                .filter(customerid=int(clean_pk))
                .first()
            )
        if not customer:
            raise Http404("مشتری مورد نظر یافت نشد.")
        return customer

    def _get_customer_group_link(self, customer):
        c2g = None
        if getattr(customer, "gcustomerid", None):
            c2g = (
                Customer2Group.objects.using("plus")
                .filter(gcustomerid__iexact=str(customer.gcustomerid).strip())
                .first()
            )
        if not c2g and getattr(customer, "customerid", None):
            c2g = (
                Customer2Group.objects.using("plus")
                .filter(customerid=customer.customerid)
                .first()
            )
        return c2g

    def _resolve_edit_pk(self, customer, fallback_pk):
        raw = (
            getattr(customer, "gcustomerid", None)
            or getattr(customer, "customerid", None)
            or fallback_pk
        )
        return str(raw).strip()

    def get(self, request, pk, *args, **kwargs):
        customer = self._get_customer(pk)
        groups = list(
            Customergroup.objects.using("plus").all().order_by("groupname")
        )
        c2g = self._get_customer_group_link(customer)
        areas = _area_rows()
        for area in areas:
            area.option_id = _clean_guid_str(area.gareageographyid).lower()
        selected_area_id = _clean_guid_str(getattr(customer, "gareageoghrafiid", None)).lower()

        selected_group_id = ""
        if c2g:
            raw_group_gid = (c2g.gcustomergroupid or "").strip().lower()
            for grp in groups:
                grp_gid = (grp.gcustomergroupid or "").strip().lower()
                if (raw_group_gid and grp_gid == raw_group_gid) or (
                    c2g.customergroupid
                    and grp.customergroupid == c2g.customergroupid
                ):
                    selected_group_id = grp.gcustomergroupid
                    break

        initial_phone = (customer.mobile or customer.phone or "").strip()
        initial_address = (customer.address or "").strip()
        edit_pk = self._resolve_edit_pk(customer, pk)
        return_to = request.GET.get("from", "").strip()
        cancel_url = (
            reverse("core:customer_detail", kwargs={"pk": edit_pk})
            if return_to == "detail"
            else reverse("core:customers")
        )

        return render(
            request,
            self.template_name,
            {
                "customer": customer,
                "edit_pk": edit_pk,
                "groups": groups,
                "custname": customer.custname or "",
                "phone": initial_phone,
                "address": initial_address,
                "selected_group_id": selected_group_id,
                "areas": areas,
                "selected_area_id": selected_area_id,
                "area_missing": bool(selected_area_id and not any(area.option_id == selected_area_id for area in areas)),
                "return_to": return_to,
                "cancel_url": cancel_url,
            },
        )

    def post(self, request, pk, *args, **kwargs):
        customer = self._get_customer(pk)
        edit_pk = self._resolve_edit_pk(customer, pk)
        return_to = (
            request.POST.get("return_to") or request.GET.get("from") or ""
        ).strip()
        cancel_url = (
            reverse("core:customer_detail", kwargs={"pk": edit_pk})
            if return_to == "detail"
            else reverse("core:customers")
        )

        custname = request.POST.get("custname", "").strip()
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()
        selected_group_id = request.POST.get("customer_group", "").strip()
        areas = _area_rows()
        for area in areas:
            area.option_id = _clean_guid_str(area.gareageographyid).lower()
        # Older clients omitting this field must not silently clear the stored region.
        area_submitted = 'area_id' in request.POST
        selected_area_id = _clean_guid_str(request.POST.get(
            'area_id', getattr(customer, 'gareageoghrafiid', None))).lower()
        selected_area = next((area for area in areas
                              if _clean_guid_str(area.gareageographyid).lower() == selected_area_id), None)

        groups = list(
            Customergroup.objects.using("plus").all().order_by("groupname")
        )

        errors = []
        if area_submitted and selected_area_id and selected_area is None:
            errors.append('منطقه انتخاب‌شده معتبر نیست.')
        if not custname:
            errors.append("نام مشتری الزامی است.")
        if not selected_group_id:
            errors.append("انتخاب گروه مشتری الزامی است.")

        group = None
        if selected_group_id:
            group = (
                Customergroup.objects.using("plus")
                .filter(gcustomergroupid__iexact=selected_group_id)
                .first()
            )
            if not group:
                errors.append("گروه مشتری انتخاب‌شده نامعتبر است.")

        if errors:
            return render(
                request,
                self.template_name,
                {
                    "customer": customer,
                    "edit_pk": edit_pk,
                    "groups": groups,
                    "errors": errors,
                    "custname": custname,
                    "phone": phone,
                    "address": address,
                    "selected_group_id": selected_group_id,
                    "areas": areas,
                    "selected_area_id": selected_area_id,
                    "area_missing": bool(selected_area_id and not any(area.option_id == selected_area_id for area in areas)),
                    "return_to": return_to,
                    "cancel_url": cancel_url,
                },
            )

        try:
            plus_user = getattr(request, "plus_user", None)
            updated_by = getattr(plus_user, "uname", "") if plus_user else ""
            shamsi_date = jdatetime.date.today().strftime("%Y/%m/%d")

            with transaction.atomic(using="plus"):
                update_fields = [
                    "custname",
                    "customername",
                    "phone",
                    "mobile",
                    "address",
                    "lastupdatedby",
                    "lastupdateddate",
                ]
                customer.custname = custname
                customer.customername = custname
                customer.phone = phone
                customer.mobile = phone
                customer.address = address
                if area_submitted:
                    customer.gareageoghrafiid = selected_area.gareageographyid if selected_area else None
                    update_fields.append('gareageoghrafiid')
                customer.lastupdatedby = updated_by
                customer.lastupdateddate = shamsi_date

                if not getattr(customer, "gcustomerid", None):
                    customer.gcustomerid = str(uuid.uuid4()).upper()
                    update_fields.append("gcustomerid")

                # Sync or repair Tblsubdetailgroup for real tblCustomer rows
                if getattr(getattr(customer, "_meta", None), "db_table", None) == "tblCustomer":
                    if not customer.gsubdetailid:
                        customer.gsubdetailid = str(uuid.uuid4()).upper()
                        update_fields.append("gsubdetailid")
                    if not customer.gcompanyid:
                        customer.gcompanyid = CUSTOMER_COMPANY_GID
                        update_fields.append("gcompanyid")
                    if customer.custtypecode is None:
                        customer.custtypecode = 2
                        update_fields.append("custtypecode")

                    try:
                        updated_sd = (
                            Tblsubdetailgroup.objects.using("plus")
                            .filter(gsubdetailid__iexact=str(customer.gsubdetailid).strip())
                            .update(subdetailname=custname[:100])
                        )
                        if not updated_sd:
                            _create_customer_subdetail_group_record(
                                gsubdetailid=str(customer.gsubdetailid).strip(),
                                custno=str(customer.custno or "1").strip()[:20],
                                custname=custname,
                            )
                    except (DatabaseError, DatabaseOperationForbidden):
                        pass

                customer.save(using="plus", update_fields=update_fields)

                c2g = self._get_customer_group_link(customer)
                if c2g:
                    c2g.customergroupid = group.customergroupid
                    c2g.gcustomergroupid = group.gcustomergroupid
                    if getattr(customer, "customerid", None):
                        c2g.customerid = customer.customerid
                    if (
                        getattr(customer, "gcustomerid", None)
                        and not c2g.gcustomerid
                    ):
                        c2g.gcustomerid = customer.gcustomerid
                    if group.gcompanyid:
                        c2g.gcompanyid = group.gcompanyid
                    c2g.save(
                        using="plus",
                        update_fields=[
                            "customergroupid",
                            "gcustomergroupid",
                            "customerid",
                            "gcustomerid",
                            "gcompanyid",
                        ],
                    )
                else:
                    Customer2Group.objects.using("plus").create(
                        customergroupid=group.customergroupid,
                        customerid=getattr(customer, "customerid", None),
                        gcustomerid=customer.gcustomerid,
                        gcustomergroupid=group.gcustomergroupid,
                        gcustomer2groupid=str(uuid.uuid4()).upper(),
                        gcompanyid=group.gcompanyid,
                    )

            if return_to == "detail":
                final_pk = self._resolve_edit_pk(customer, edit_pk)
                return redirect("core:customer_detail", pk=final_pk)
            return redirect("core:customers")

        except Exception as exc:
            return render(
                request,
                self.template_name,
                {
                    "customer": customer,
                    "edit_pk": edit_pk,
                    "groups": groups,
                    "errors": [f"خطا در ویرایش اطلاعات: {str(exc)}"],
                    "custname": custname,
                    "phone": phone,
                    "address": address,
                    "selected_group_id": selected_group_id,
                    "areas": areas,
                    "selected_area_id": selected_area_id,
                    "area_missing": bool(selected_area_id and not any(area.option_id == selected_area_id for area in areas)),
                    "return_to": return_to,
                    "cancel_url": cancel_url,
                },
            )


_DIGIT_TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def _normalize_shamsi_date_and_sort_key(raw_date, raw_time=""):
    """Normalize Shamsi date/time strings and build a deterministic chronological sort tuple."""
    clean_date = str(raw_date or "").strip().translate(_DIGIT_TRANSLATION)
    clean_time = str(raw_time or "").strip().translate(_DIGIT_TRANSLATION)

    year, month, day = 0, 0, 0
    display_date = clean_date or "-"

    if clean_date and clean_date != "-":
        sep = "/" if "/" in clean_date else ("-" if "-" in clean_date else None)
        if sep:
            parts = [p.strip() for p in clean_date.split(sep)]
            if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
                year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
                display_date = f"{year:04d}/{month:02d}/{day:02d}"

    hour, minute = 0, 0
    if clean_time and ":" in clean_time:
        t_parts = [p.strip() for p in clean_time.split(":")]
        if len(t_parts) >= 2 and t_parts[0].isdigit() and t_parts[1].isdigit():
            hour, minute = int(t_parts[0]), int(t_parts[1])

    has_valid_date = (year, month, day) != (0, 0, 0)
    iso_token = (
        f"{year:04d}{month:02d}{day:02d}_{hour:02d}{minute:02d}"
        if has_valid_date
        else ""
    )
    return display_date, has_valid_date, (year, month, day, hour, minute), iso_token


def _extract_raw_sanad_id(rad):
    """Extract raw GSanadID string from Tblsanadrad or mock object without lazy FK queries."""
    if hasattr(rad, "__dict__") and "gsanadid_id" in rad.__dict__:
        val = rad.__dict__.get("gsanadid_id")
        return str(val).strip() if val else ""
    if hasattr(rad, "gsanadid_id"):
        val = getattr(rad, "gsanadid_id", None)
        return str(val).strip() if val else ""
    raw_fk = getattr(rad, "gsanadid", None)
    if isinstance(raw_fk, str):
        return raw_fk.strip()
    if raw_fk is not None and hasattr(raw_fk, "gsanadid"):
        val = getattr(raw_fk, "gsanadid", None)
        return str(val).strip() if val else ""
    return ""


def _resolve_rad_date_and_time(rad, sanad=None):
    """Resolve Shamsi voucher date and time for a Tblsanadrad payment row."""
    raw_date = ""
    raw_time = ""

    if sanad is not None:
        raw_date = (
            getattr(sanad, "sanaddate", None)
            or getattr(sanad, "createddate", None)
            or ""
        ).strip()
        raw_time = (getattr(sanad, "sanadtime", None) or "").strip()

    rad_created = getattr(rad, "createddate", None)
    if not raw_date and rad_created:
        if hasattr(rad_created, "date"):
            greg_date = rad_created.date()
            raw_date = jdatetime.date.fromgregorian(date=greg_date).strftime(
                "%Y/%m/%d"
            )
            if not raw_time and hasattr(rad_created, "strftime"):
                raw_time = rad_created.strftime("%H:%M")
        elif hasattr(rad_created, "year") and hasattr(rad_created, "month"):
            raw_date = jdatetime.date.fromgregorian(date=rad_created).strftime(
                "%Y/%m/%d"
            )
        else:
            raw_date = str(rad_created).strip()[:10]

    return raw_date, raw_time


class CustomerDetailView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/customer_detail.html"

    def _get_customer(self, pk):
        clean_pk = str(pk or "").strip()
        if not clean_pk:
            raise Http404("مشتری مورد نظر یافت نشد.")

        customer = (
            self._customers()
            .filter(gcustomerid__iexact=clean_pk)
            .first()
        )
        if not customer and clean_pk.isdigit():
            customer = (
                self._customers()
                .filter(customerid=int(clean_pk))
                .first()
            )
        if not customer:
            raise Http404("مشتری مورد نظر یافت نشد.")
        return customer

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pk = self.kwargs.get("pk")
        customer = self._get_customer(pk)

        raw_pk = (
            getattr(customer, "gcustomerid", None)
            or getattr(customer, "customerid", None)
            or pk
        )
        customer_pk = str(raw_pk).strip()
        clean_cust_gid = str(getattr(customer, "gcustomerid", "") or "").strip()
        clean_sub_id = str(getattr(customer, "gsubdetailid", "") or "").strip()

        # 1. Customer Group & Assigned Visitor (DatabaseError-safe)
        group_name = ""
        try:
            c2g = None
            if clean_cust_gid:
                c2g = (
                    Customer2Group.objects.using("plus")
                    .filter(gcustomerid__iexact=clean_cust_gid)
                    .first()
                )
            if not c2g and getattr(customer, "customerid", None):
                c2g = (
                    Customer2Group.objects.using("plus")
                    .filter(customerid=customer.customerid)
                    .first()
                )
            if c2g:
                grp = None
                if getattr(c2g, "gcustomergroupid", None):
                    grp = (
                        Customergroup.objects.using("plus")
                        .filter(
                            gcustomergroupid__iexact=str(
                                c2g.gcustomergroupid
                            ).strip()
                        )
                        .first()
                    )
                if not grp and getattr(c2g, "customergroupid", None):
                    grp = (
                        Customergroup.objects.using("plus")
                        .filter(customergroupid=c2g.customergroupid)
                        .first()
                    )
                if grp and getattr(grp, "groupname", None):
                    group_name = grp.groupname
        except DatabaseError:
            group_name = ""

        visitor_name = "بدون ویزیتور"
        has_visitor = False
        if clean_cust_gid:
            try:
                vis_link = (
                    Visitortocustomer.objects.using("plus")
                    .filter(
                        gcustomerid__iexact=clean_cust_gid,
                        gvisitorid__isnull=False,
                    )
                    .first()
                )
                if vis_link and getattr(vis_link, "gvisitorid", None):
                    vis_gid = str(vis_link.gvisitorid).strip()
                    vis_obj = (
                        ViewAllvisitors.objects.using("plus")
                        .filter(gvisitorid__iexact=vis_gid)
                        .first()
                    )
                    if vis_obj:
                        resolved_vname = (
                            getattr(vis_obj, "vizitorname", None)
                            or getattr(vis_obj, "personname", None)
                            or ""
                        ).strip()
                        if resolved_vname:
                            visitor_name = resolved_vname
                            has_visitor = True
            except DatabaseError:
                pass

        # 2. Customer Accounting Balance & Pays from Tblsanadrad (+ Tblsanad dates)
        hesab = 0
        pay_rows = []
        if clean_sub_id:
            agg = (
                Tblsanadrad.objects.using("plus")
                .filter(gsubdetailid__iexact=clean_sub_id)
                .aggregate(
                    total_debit=Sum("debit"),
                    total_credit=Sum("credit"),
                )
            )
            total_debit = Decimal(str(agg.get("total_debit") or 0))
            total_credit = Decimal(str(agg.get("total_credit") or 0))
            hesab = int(total_debit - total_credit)

            pay_rows = list(
                Tblsanadrad.objects.using("plus").filter(
                    gsubdetailid__iexact=clean_sub_id,
                    credit__gt=0,
                )
            )

        if hesab > 0:
            status_code = "debtor"
            status_name = "بدهکار"
        elif hesab < 0:
            status_code = "creditor"
            status_name = "بستانکار"
        else:
            status_code = "settled"
            status_name = "تسویه"

        sanad_id_variants = list(
            {
                variant
                for rad in pay_rows
                for raw_sid in [_extract_raw_sanad_id(rad)]
                if raw_sid
                for variant in (raw_sid, raw_sid.upper(), raw_sid.lower())
            }
        )
        sanad_map = {}
        if sanad_id_variants:
            try:
                sanad_objs = Tblsanad.objects.using("plus").filter(
                    gsanadid__in=sanad_id_variants
                )
                sanad_map = {
                    str(s.gsanadid).strip().lower(): s
                    for s in sanad_objs
                    if getattr(s, "gsanadid", None)
                }
            except DatabaseError:
                sanad_map = {}

        pays = []
        total_pays_amount = 0
        for seq_idx, rad in enumerate(pay_rows):
            raw_sid = _extract_raw_sanad_id(rad)
            sanad = sanad_map.get(raw_sid.lower()) if raw_sid else None
            if sanad is None:
                inline_fk = getattr(rad, "gsanadid", None)
                if inline_fk is not None and not isinstance(inline_fk, str):
                    sanad = inline_fk

            raw_date, raw_time = _resolve_rad_date_and_time(rad, sanad)
            display_date, has_date, sort_tuple, iso_token = (
                _normalize_shamsi_date_and_sort_key(raw_date, raw_time)
            )
            amount = int(Decimal(str(getattr(rad, "credit", 0) or 0)))

            sanad_no = ""
            if sanad is not None and getattr(sanad, "sanadno", None):
                sanad_no = str(sanad.sanadno).strip()
            elif getattr(rad, "serialid", None):
                sanad_no = str(rad.serialid).strip()

            desc = (getattr(rad, "description", "") or "").strip()
            if not desc and sanad is not None:
                desc = (getattr(sanad, "sanaddesc", "") or "").strip()

            is_void = void_payment(rad, sanad)
            if not is_void:
                total_pays_amount += amount
            pays.append(
                {
                    "kind": "pay",
                    "kind_label": "سند ابطالی" if is_void else "پرداختی مشتری",
                    "is_cancelled": is_void,
                    "id": str(getattr(rad, "gsanadradid", "") or ""),
                    "number": sanad_no,
                    "date": display_date,
                    "time": raw_time,
                    "has_date": has_date,
                    "sort_tuple": sort_tuple,
                    "sort_seq": seq_idx,
                    "sort_token": iso_token,
                    "amount": amount,
                    "description": desc or "ثبت دریافت از مشتری",
                    "status_name": "سند ابطالی" if is_void else "بستانکار",
                    "chip_class": "status-chip--rejected" if is_void else "status-chip--approved",
                    "dot_class": "" if is_void else "status-dot",
                    "detail_url": "",
                }
            )

        # 3. Customer Sale Factors from Salefactormaster + Salefactordetail
        factor_masters = []
        if clean_cust_gid:
            factor_masters = list(
                self._documents(Salefactormaster).filter(
                    gcustomerid__iexact=clean_cust_gid
                )
            )

        factor_status_map = {}
        if factor_masters:
            try:
                sf_statuses = Salefactorstatus.objects.using("plus").all()
                factor_status_map = {
                    s.salefactorstatuscode: s.salefactorstatusname
                    for s in sf_statuses
                }
            except DatabaseError:
                factor_status_map = {}

        master_guid_variants = list(
            {
                variant
                for sf in factor_masters
                if getattr(sf, "gsalefactormasterid", None)
                for raw_gid in [str(sf.gsalefactormasterid).strip()]
                if raw_gid
                for variant in (raw_gid, raw_gid.upper(), raw_gid.lower())
            }
        )
        factor_line_totals = {}
        if master_guid_variants:
            detail_agg = (
                Salefactordetail.objects.using("plus")
                .filter(gsalefactormasterid__in=master_guid_variants)
                .values("gsalefactormasterid")
                .annotate(
                    line_net=Sum(
                        (F("quantity") * F("unitprice"))
                        - Coalesce(F("discount"), Value(0)),
                        output_field=DecimalField(),
                    )
                )
            )
            for row in detail_agg:
                raw_mid = row.get("gsalefactormasterid")
                if raw_mid:
                    mid_key = str(raw_mid).strip().lower()
                    factor_line_totals[mid_key] = factor_line_totals.get(
                        mid_key, Decimal("0")
                    ) + Decimal(str(row.get("line_net") or 0))

        factor_visitors = _resolve_factor_visitors(factor_masters)
        customer_area_name = _area_map().get(_clean_guid_str(getattr(customer, 'gareageoghrafiid', None)).lower(), 'بدون منطقه')
        factors = []
        total_factors_amount = 0
        for seq_idx, sf in enumerate(factor_masters):
            sf_guid = str(getattr(sf, "gsalefactormasterid", "") or "").strip()
            sf_key = sf_guid.lower()
            line_net = factor_line_totals.get(sf_key, Decimal("0"))
            master_discount = Decimal(str(getattr(sf, "discount", 0) or 0))
            payable_amount = int(line_net - master_discount)

            raw_fdate = (
                getattr(sf, "salefactordate", None)
                or getattr(sf, "createddate", None)
                or ""
            ).strip()
            raw_ftime = (getattr(sf, "salefactortime", None) or "").strip()
            display_date, has_date, sort_tuple, iso_token = (
                _normalize_shamsi_date_and_sort_key(raw_fdate, raw_ftime)
            )

            sf_status_name = factor_status_map.get(
                getattr(sf, "salefactorstatuscode", None), "ثبت شده"
            )
            is_cancelled = cancelled_factor_status(sf_status_name)
            if not is_cancelled:
                total_factors_amount += payable_amount
            style = ({'chip_class': 'status-chip--rejected', 'dot_class': ''}
                     if is_cancelled else get_status_style(sf_status_name))
            detail_url = (
                f"{reverse('core:factor_detail', kwargs={'pk': sf_guid})}?from_customer={quote(customer_pk)}"
                if sf_guid
                else ""
            )

            factors.append(
                {
                    "kind": "factor",
                    "kind_label": "فاکتور فروش",
                    "is_cancelled": is_cancelled,
                    "customer_name": customer.custname,
                    "area_name": customer_area_name,
                    "visitor_name": factor_visitors.get(_clean_guid_str(sf_guid).lower(), "بدون ویزیتور"),
                    "id": sf_guid,
                    "number": str(getattr(sf, "salefactorno", "") or "").strip(),
                    "date": display_date,
                    "time": raw_ftime,
                    "has_date": has_date,
                    "sort_tuple": sort_tuple,
                    "sort_seq": seq_idx,
                    "sort_token": iso_token,
                    "amount": payable_amount,
                    "description": (
                        getattr(sf, "salefactordesc", "") or ""
                    ).strip(),
                    "status_name": sf_status_name,
                    "chip_class": style["chip_class"],
                    "dot_class": style["dot_class"],
                    "detail_url": detail_url,
                }
            )

        # 4. Merge & Order Chronologically by Date
        raw_order = (self.request.GET.get("order") or "date_desc").strip().lower()
        current_order = "date_asc" if raw_order in ("date_asc", "asc", "oldest") else "date_desc"

        raw_type = (self.request.GET.get("type") or "all").strip().lower()
        current_type = raw_type if raw_type in ("all", "factor", "pay") else "all"

        transactions = pays + factors
        if current_order == "date_asc":
            transactions.sort(
                key=lambda item: (
                    0 if item["has_date"] else 1,
                    item["sort_tuple"],
                    0 if item["kind"] == "factor" else 1,
                    item["number"],
                    item["sort_seq"],
                )
            )
        else:
            transactions.sort(
                key=lambda item: (
                    0 if item["has_date"] else 1,
                    tuple(-v for v in item["sort_tuple"]),
                    0 if item["kind"] == "factor" else 1,
                    item["sort_seq"],
                )
            )

        for rank_idx, entry in enumerate(transactions):
            entry["chronological_rank"] = rank_idx
            entry["is_initially_visible"] = (
                current_type == "all" or entry["kind"] == current_type
            )

        visible_transactions_count = sum(
            1 for item in transactions if item["is_initially_visible"]
        )

        context.update(
            {
                "customer": customer,
                "customer_pk": customer_pk,
                "group_name": group_name,
                "visitor_name": visitor_name,
                "has_visitor": has_visitor,
                "hesab": hesab,
                "status_code": status_code,
                "status_name": status_name,
                "transactions": transactions,
                "pays": pays,
                "factors": factors,
                "pays_count": len(pays),
                "factors_count": len(factors),
                "total_transactions_count": len(transactions),
                "visible_transactions_count": visible_transactions_count,
                "total_pays_amount": total_pays_amount,
                "total_factors_amount": total_factors_amount,
                "current_type": current_type,
                "current_order": current_order,
            }
        )
        return context


def get_status_style(status_name):
    """Maps status names to visual styles."""
    if not status_name:
        return {"chip_class": "status-chip--pending", "dot_class": "status-dot"}

    if any(kw in status_name for kw in ["تایید", "ثبت", "موفق"]):
        return {
            "chip_class": "status-chip--approved",
            "dot_class": "status-dot",
        }
    elif any(kw in status_name for kw in ["پرداخت", "تسویه"]):
        return {"chip_class": "status-chip--paid", "dot_class": ""}
    elif any(kw in status_name for kw in ["ابطال", "رد", "حذف"]):
        return {"chip_class": "status-chip--rejected", "dot_class": ""}
    else:
        return {"chip_class": "status-chip--pending", "dot_class": "status-dot"}


def _normalize_persian_status_text(text):
    """Normalize Persian/Arabic letters, ZWNJ, and whitespace for exact status comparisons."""
    if not text:
        return ""
    cleaned = (
        str(text)
        .strip()
        .replace("ي", "ی")
        .replace("ك", "ک")
        .replace("ة", "ه")
    )
    for ch in (" ", "\t", "\n", "\r", "\u200c", "\u200b", "\u200d", "\ufeff"):
        cleaned = cleaned.replace(ch, "")
    return cleaned


def _sales_status_tabs(statuses, code_field, name_field, prefactor=False):
    """Limit navigation labels without changing status maps or stored document codes."""
    from .transaction_styling import normalized_text
    def key(value):
        return normalized_text(str(value or '')).replace('ي', 'ی').replace('ك', 'ک').replace('ئ', 'ی').replace('أ', 'ا').replace('إ', 'ا')
    groups = [
        ('ثبت شده', ('ثبت شده',)),
        ('تائید شده', ('تایید شده', 'تأیید شده', 'تایید', 'تأیید')),
    ]
    groups += ([('حواله انبار', ('حواله انبار', 'تبدیل به حواله انبار')),
                ('فاکتور فروش', ('فاکتور فروش', 'تبدیل به فاکتور فروش'))] if prefactor else
               [('تبدیل به پیش فاکتور', ('تبدیل به پیش فاکتور', 'تبدیل به پیشفاکتور')),
                ('در حال پیگیری', ('در حال پیگیری', 'پیگیری'))])
    tabs = []
    for label, aliases in groups:
        matches = {key(alias) for alias in aliases}
        for status in statuses:
            if key(getattr(status, name_field)) in matches:
                tabs.append({'code': getattr(status, code_field), 'name': label})
                break
    return tabs


def _is_sabt_shode_status(status_name):
    """Return True strictly when a Sale Request status represents 'ثبت شده'."""
    return _normalize_persian_status_text(status_name) == "ثبتشده"


def _is_shortage_eligible_status(status_code, status_name):
    """Return True strictly when a Sale Request has status code 8 or status 'پیگیری'."""
    if status_code is not None:
        try:
            if int(status_code) == 8:
                return True
        except (TypeError, ValueError):
            pass
    return _normalize_persian_status_text(status_name) in ("پیگیری", "درحالپیگیری")


def _is_shortage_detail_item(detail):
    """Return True for any Salerequestdetail whose status code is NOT 5."""
    code = getattr(detail, "salerequestdetailstatuscode", None)
    if code is None:
        return True
    try:
        return int(code) != 5
    except (TypeError, ValueError):
        return str(code).strip() != "5"


def _resolve_sale_request_status(master):
    """Resolve status label and whether the Sale Request can be edited/deleted."""
    status_name = "ثبت شده" if getattr(master, "salerequeststatuscode", None) == 1 else "نامشخص"
    try:
        status_obj = (
            Salerequeststatus.objects.using("plus")
            .filter(salerequeststatuscode=master.salerequeststatuscode)
            .first()
        )
        if status_obj and getattr(status_obj, "salerequeststatusname", None):
            status_name = status_obj.salerequeststatusname
    except (DatabaseError, DatabaseOperationForbidden):
        pass
    return status_name, _is_sabt_shode_status(status_name)


def _guid_case_variants(values):
    """Return deduplicated stripped/upper/lower GUID strings for SQLite & SQL Server __in."""
    variants = set()
    for val in values:
        if not val:
            continue
        cleaned = _clean_guid_str(val)
        if cleaned:
            variants.add(cleaned)
            variants.add(cleaned.upper())
            variants.add(cleaned.lower())
    return list(variants)


def _batch_sale_request_totals(masters):
    """Batch-aggregate net total amounts for Salerequestmaster records (no N+1)."""
    masters = list(masters)
    totals_by_guid = {}
    totals_by_int = {}
    if not masters:
        return totals_by_guid, totals_by_int

    guid_variants = _guid_case_variants(
        getattr(m, "gsalerequestmasterid", None) for m in masters
    )
    int_ids = [
        getattr(m, "salerequestmasterid", None)
        for m in masters
        if getattr(m, "salerequestmasterid", None) is not None
    ]

    detail_q = Q()
    if guid_variants:
        detail_q |= Q(gsalerequestmasterid__in=guid_variants)
    if int_ids:
        detail_q |= Q(salerequestmasterid__in=int_ids)

    if not detail_q:
        return totals_by_guid, totals_by_int

    try:
        details_agg = (
            Salerequestdetail.objects.using("plus")
            .filter(detail_q)
            .values("gsalerequestmasterid", "salerequestmasterid")
            .annotate(
                line_net=Sum(
                    (F("quantity") * F("unitprice"))
                    - Coalesce(F("discount"), Value(0)),
                    output_field=DecimalField(),
                )
            )
        )
        for row in details_agg:
            if not isinstance(row, dict):
                continue
            net_val = int(row.get("line_net") or 0)
            gkey = _clean_guid_str(row.get("gsalerequestmasterid")).lower()
            if gkey:
                totals_by_guid[gkey] = totals_by_guid.get(gkey, 0) + net_val
            mid = row.get("salerequestmasterid")
            if mid is not None:
                totals_by_int[mid] = totals_by_int.get(mid, 0) + net_val
    except (DatabaseError, DatabaseOperationForbidden):
        pass

    return totals_by_guid, totals_by_int


def _load_visitor_lookup_maps():
    """Batch-load visitor display names indexed by GVisitorID, VisitorID, and GSubDetailID."""
    by_guid = {}
    by_int = {}
    by_subdetail = {}
    try:
        rows = ViewAllvisitors.objects.using("plus").values(
            "gvisitorid", "visitorid", "gsubdetailid", "vizitorname", "personname"
        )
        for row in rows:
            if not isinstance(row, dict):
                continue
            name = (row.get("vizitorname") or row.get("personname") or "").strip()
            if not name:
                continue
            gvid = _clean_guid_str(row.get("gvisitorid")).lower()
            if gvid and gvid not in by_guid:
                by_guid[gvid] = name
            vid = row.get("visitorid")
            if vid is not None and vid not in by_int:
                by_int[vid] = name
            gsub = _clean_guid_str(row.get("gsubdetailid")).lower()
            if gsub and gsub not in by_subdetail:
                by_subdetail[gsub] = name
    except (DatabaseError, DatabaseOperationForbidden):
        pass
    return by_guid, by_int, by_subdetail


def _resolve_visitor_from_link(gvisitorid, visitorid, by_guid, by_int):
    """Resolve visitor name from a junction row's GUID or integer ID."""
    if gvisitorid:
        key = _clean_guid_str(gvisitorid).lower()
        if key in by_guid:
            return by_guid[key]
    if visitorid is not None and visitorid in by_int:
        return by_int[visitorid]
    return ""


def _resolve_sale_request_visitors(masters, visitor_maps=None):
    """Batch-resolve visitor names for Salerequestmaster records (no N+1)."""
    masters = list(masters)
    if not masters:
        return {}

    by_guid, by_int, by_subdetail = visitor_maps or _load_visitor_lookup_maps()
    if not (by_guid or by_int or by_subdetail):
        return {}

    guid_variants = _guid_case_variants(
        getattr(m, "gsalerequestmasterid", None) for m in masters
    )
    int_ids = [
        getattr(m, "salerequestmasterid", None)
        for m in masters
        if getattr(m, "salerequestmasterid", None) is not None
    ]

    link_by_guid = {}
    link_by_int = {}
    try:
        srv_q = Q()
        if guid_variants:
            srv_q |= Q(gsalerequestid__in=guid_variants)
        if int_ids:
            srv_q |= Q(salerequestid__in=int_ids)
        if srv_q:
            links = Salerequesttovisitor.objects.using("plus").filter(srv_q).values(
                "gsalerequestid", "salerequestid", "gvisitorid", "visitorid"
            )
            for row in links:
                if not isinstance(row, dict):
                    continue
                vname = _resolve_visitor_from_link(
                    row.get("gvisitorid"), row.get("visitorid"), by_guid, by_int
                )
                if not vname:
                    continue
                gsrid = _clean_guid_str(row.get("gsalerequestid")).lower()
                if gsrid and gsrid not in link_by_guid:
                    link_by_guid[gsrid] = vname
                srid = row.get("salerequestid")
                if srid is not None and srid not in link_by_int:
                    link_by_int[srid] = vname
    except (DatabaseError, DatabaseOperationForbidden):
        pass

    resolved = {}
    unresolved_masters = []
    for m in masters:
        m_guid = _clean_guid_str(getattr(m, "gsalerequestmasterid", None)).lower()
        m_int = getattr(m, "salerequestmasterid", None)
        vname = link_by_guid.get(m_guid) or (
            link_by_int.get(m_int) if m_int is not None else ""
        )
        if not vname:
            m_vid = getattr(m, "visitorid", None)
            if m_vid is not None:
                vname = by_int.get(m_vid, "")
        if not vname:
            gsub5 = _clean_guid_str(getattr(m, "gsubdetailid5", None)).lower()
            if gsub5:
                vname = by_subdetail.get(gsub5, "")
        if m_guid and vname:
            resolved[m_guid] = vname
        elif m_guid:
            unresolved_masters.append((m_guid, m))

    # Fallback: resolve from customer's assigned visitor (VisitorToCustomer) if still unset
    if unresolved_masters and by_guid:
        cust_variants = _guid_case_variants(
            getattr(m, "gcustomerid", None) for _, m in unresolved_masters
        )
        if cust_variants:
            try:
                cust_links = (
                    Visitortocustomer.objects.using("plus")
                    .filter(gcustomerid__in=cust_variants)
                    .values("gcustomerid", "gvisitorid")
                )
                cust_to_visitor = {}
                for row in cust_links:
                    if not isinstance(row, dict):
                        continue
                    cid = _clean_guid_str(row.get("gcustomerid")).lower()
                    vid = _clean_guid_str(row.get("gvisitorid")).lower()
                    if cid and vid and vid in by_guid and cid not in cust_to_visitor:
                        cust_to_visitor[cid] = by_guid[vid]
                for m_guid, m in unresolved_masters:
                    cid = _clean_guid_str(getattr(m, "gcustomerid", None)).lower()
                    if cid and cid in cust_to_visitor:
                        resolved[m_guid] = cust_to_visitor[cid]
            except (DatabaseError, DatabaseOperationForbidden):
                pass

    return resolved


def _resolve_pre_factor_visitors(masters):
    """Batch-resolve visitor names for Prefactormaster records (no N+1)."""
    masters = list(masters)
    if not masters:
        return {}

    visitor_maps = _load_visitor_lookup_maps()
    by_guid, by_int, by_subdetail = visitor_maps
    if not (by_guid or by_int or by_subdetail):
        return {}

    guid_variants = _guid_case_variants(
        getattr(m, "gprefactormasterid", None) for m in masters
    )
    int_ids = [
        getattr(m, "prefactormasterid", None)
        for m in masters
        if getattr(m, "prefactormasterid", None) is not None
    ]

    link_by_guid = {}
    link_by_int = {}
    try:
        pfv_q = Q()
        if guid_variants:
            pfv_q |= Q(gprefactorid__in=guid_variants)
        if int_ids:
            pfv_q |= Q(prefactorid__in=int_ids)
        if pfv_q:
            links = Prefactortovisitor.objects.using("plus").filter(pfv_q).values(
                "gprefactorid", "prefactorid", "gvisitorid", "visitorid"
            )
            for row in links:
                if not isinstance(row, dict):
                    continue
                vname = _resolve_visitor_from_link(
                    row.get("gvisitorid"), row.get("visitorid"), by_guid, by_int
                )
                if not vname:
                    continue
                gpfid = str(row.get("gprefactorid") or "").strip().lower()
                if gpfid and gpfid not in link_by_guid:
                    link_by_guid[gpfid] = vname
                pfid = row.get("prefactorid")
                if pfid is not None and pfid not in link_by_int:
                    link_by_int[pfid] = vname
    except DatabaseError:
        pass

    # Optional fallback via linked Sale Request GUIDs when PreFactorToVisitor is empty
    sr_link_by_guid = {}
    unresolved_sr_guids = [
        getattr(m, "gsalerequestmasterid", None) or getattr(m, "gsalerequestid", None)
        for m in masters
        if (
            str(getattr(m, "gprefactormasterid", "") or "").strip().lower()
            not in link_by_guid
        )
    ]
    sr_variants = _guid_case_variants(unresolved_sr_guids)
    if sr_variants:
        try:
            sr_links = (
                Salerequesttovisitor.objects.using("plus")
                .filter(gsalerequestid__in=sr_variants)
                .values("gsalerequestid", "gvisitorid", "visitorid")
            )
            for row in sr_links:
                if not isinstance(row, dict):
                    continue
                vname = _resolve_visitor_from_link(
                    row.get("gvisitorid"), row.get("visitorid"), by_guid, by_int
                )
                gsrid = str(row.get("gsalerequestid") or "").strip().lower()
                if gsrid and vname and gsrid not in sr_link_by_guid:
                    sr_link_by_guid[gsrid] = vname
        except DatabaseError:
            pass

    resolved = {}
    for m in masters:
        m_guid = str(getattr(m, "gprefactormasterid", "") or "").strip().lower()
        m_int = getattr(m, "prefactormasterid", None)
        vname = link_by_guid.get(m_guid) or (
            link_by_int.get(m_int) if m_int is not None else ""
        )
        if not vname:
            gsub5 = str(getattr(m, "gsubdetailid5", "") or "").strip().lower()
            if gsub5:
                vname = by_subdetail.get(gsub5, "")
        if not vname:
            sr_guid = (
                str(
                    getattr(m, "gsalerequestmasterid", None)
                    or getattr(m, "gsalerequestid", None)
                    or ""
                )
                .strip()
                .lower()
            )
            if sr_guid:
                vname = sr_link_by_guid.get(sr_guid, "")
        if m_guid and vname:
            resolved[m_guid] = vname
    return resolved


def _resolve_factor_visitors(masters):
    """Batch-resolve visitor names for Salefactormaster records (no N+1)."""
    masters = list(masters)
    if not masters:
        return {}

    by_guid, by_int, by_subdetail = _load_visitor_lookup_maps()
    if not (by_guid or by_int or by_subdetail):
        return {}

    guid_variants = _guid_case_variants(
        getattr(m, "gsalefactormasterid", None) for m in masters
    )
    int_ids = [
        getattr(m, "salefactormasterid", None)
        for m in masters
        if getattr(m, "salefactormasterid", None) is not None
    ]

    link_by_guid = {}
    link_by_int = {}
    try:
        sfv_q = Q()
        if guid_variants:
            sfv_q |= Q(gsalefactorid__in=guid_variants)
        if int_ids:
            sfv_q |= Q(salefactorid__in=int_ids)
        if sfv_q:
            links = Salefactortovisitor.objects.using("plus").filter(sfv_q).values(
                "gsalefactorid", "salefactorid", "gvisitorid", "visitorid"
            )
            for row in links:
                if not isinstance(row, dict):
                    continue
                vname = _resolve_visitor_from_link(
                    row.get("gvisitorid"), row.get("visitorid"), by_guid, by_int
                )
                if not vname:
                    continue
                gsfid = str(row.get("gsalefactorid") or "").strip().lower()
                if gsfid and gsfid not in link_by_guid:
                    link_by_guid[gsfid] = vname
                sfid = row.get("salefactorid")
                if sfid is not None and sfid not in link_by_int:
                    link_by_int[sfid] = vname
    except DatabaseError:
        pass

    resolved = {}
    for m in masters:
        m_guid = str(getattr(m, "gsalefactormasterid", "") or "").strip().lower()
        m_int = getattr(m, "salefactormasterid", None)
        vname = ""
        direct_gvid = str(getattr(m, "gvisitorid", "") or "").strip().lower()
        if direct_gvid:
            vname = by_guid.get(direct_gvid, "")
        if not vname:
            vname = link_by_guid.get(m_guid) or (
                link_by_int.get(m_int) if m_int is not None else ""
            )
        if not vname:
            gsub5 = str(getattr(m, "gsubdetailid5", "") or "").strip().lower()
            if gsub5:
                vname = by_subdetail.get(gsub5, "")
        if m_guid and vname:
            resolved[m_guid] = vname
    return resolved
    
    
class SaleRequestListView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/sale_request_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        customer_areas = _customer_areas(self._customers())
        query = self.request.GET.get("q", "").strip()
        status_filter = self.request.GET.get("status", "all").strip()

        # 1. Fetch all available statuses from DB
        statuses = (
            Salerequeststatus.objects.using("plus")
            .all()
            .order_by("salerequeststatuscode")
        )
        status_map = {
            s.salerequeststatuscode: s.salerequeststatusname for s in statuses
        }

        # 2. Fetch Sale Requests QuerySet
        sale_requests_qs = (
            self._documents(Salerequestmaster)
            .all()
            .order_by("-salerequestdate", "-salerequestno")
        )

        # Filter by selected status tab (if not 'all')
        if status_filter != "all" and status_filter.isdigit():
            sale_requests_qs = sale_requests_qs.filter(
                salerequeststatuscode=int(status_filter)
            )

        # Apply the display limit after area/visitor/search filtering.
        sale_requests_list = list(sale_requests_qs)

        # 3. Batch Fetch Customer Names, Visitor Names & Totals (prevents N+1 query issue)
        customer_ids = _guid_case_variants(
            sr.gcustomerid for sr in sale_requests_list if sr.gcustomerid
        )
        customer_map = {}
        if customer_ids:
            customers = self._customers().filter(
                gcustomerid__in=customer_ids
            )
            customer_map = {
                _clean_guid_str(c.gcustomerid).lower(): c.custname
                for c in customers
                if getattr(c, "gcustomerid", None)
            }

        visitor_map = _resolve_sale_request_visitors(sale_requests_list)
        totals_by_guid, totals_by_int = _batch_sale_request_totals(
            sale_requests_list
        )

        # 4. Construct Final Data List
        sale_requests = []
        for sr in sale_requests_list:
            cust_key = _clean_guid_str(sr.gcustomerid).lower()
            customer_name = (
                customer_map.get(cust_key)
                or sr.requestman
                or "مشتری نامشخص"
            )
            sr_key = _clean_guid_str(
                getattr(sr, "gsalerequestmasterid", None)
            ).lower()
            sr_int = getattr(sr, "salerequestmasterid", None)
            resolved_visitor = visitor_map.get(sr_key, "")
            visitor_name = resolved_visitor or "بدون ویزیتور"

            if sr_key and sr_key in totals_by_guid:
                total_amount = totals_by_guid[sr_key]
            elif sr_int is not None and sr_int in totals_by_int:
                total_amount = totals_by_int[sr_int]
            else:
                total_amount = 0

            sr_no = sr.salerequestno or ""
            # Search by keyword (Sale Request No, Customer Name, or Visitor Name)
            if (
                query
                and query not in sr_no
                and query not in customer_name
                and query not in visitor_name
            ):
                continue

            if sr.salerequeststatuscode == 1:
                default_status = "ثبت شده"
            elif sr.salerequeststatuscode == 8:
                default_status = "پیگیری"
            else:
                default_status = "نامشخص"
            status_name = status_map.get(
                sr.salerequeststatuscode, default_status
            )
            style = get_status_style(status_name)
            can_modify = _is_sabt_shode_status(status_name)
            can_view_shortages = _is_shortage_eligible_status(
                sr.salerequeststatuscode, status_name
            )

            sale_requests.append(
                {
                    "id": sr.gsalerequestmasterid,
                    "branch_id": _clean_guid_str(getattr(sr, "gbranchid", None)).lower(),
                    "number": sr_no,
                    "date": sr.salerequestdate or sr.createddate or "-",
                    "area_id": customer_areas.get(_clean_guid_str(sr.gcustomerid).lower(), ("", "بدون منطقه"))[0],
                    "area_name": customer_areas.get(_clean_guid_str(sr.gcustomerid).lower(), ("", "بدون منطقه"))[1],
                    "customer_name": customer_name,
                    "visitor_name": visitor_name,
                    "has_visitor": bool(resolved_visitor),
                    "total_amount": total_amount,
                    "status_code": sr.salerequeststatuscode,
                    "status_name": status_name,
                    "can_modify": can_modify,
                    "can_convert": sr.salerequeststatuscode in (1, 2, 3) and not is_visitor(self.request.plus_user),
                    "can_view_shortages": can_view_shortages,
                    "chip_class": style["chip_class"],
                    "dot_class": style["dot_class"],
                }
            )

        context["sale_requests"] = sale_requests
        context["statuses"] = _sales_status_tabs(statuses, "salerequeststatuscode", "salerequeststatusname")
        context["current_status"] = status_filter
        context["query"] = query
        _document_filters(self.request, context, "sale_requests")
        return context


class SaleRequestDetailView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/sale_request_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # 1. Retrieve Sale Request ID from URL kwargs or GET parameters
        sale_request_id = self.kwargs.get("pk") or self.request.GET.get("id")

        if sale_request_id:
            master = (
                self._documents(Salerequestmaster)
                .filter(gsalerequestmasterid=str(sale_request_id).strip())
                .first()
            )
        else:
            # Fallback to the latest sale request only if no ID was provided at all
            master = (
                self._documents(Salerequestmaster)
                .order_by("-salerequestdate", "-salerequestno")
                .first()
            )

        if not master:
            context["sale_request_found"] = False
            return context

        context["sale_request_found"] = True
        context["master"] = master

        # 2. Fetch Status
        status_obj = (
            Salerequeststatus.objects.using("plus")
            .filter(salerequeststatuscode=master.salerequeststatuscode)
            .first()
        )
        if status_obj and getattr(status_obj, "salerequeststatusname", None):
            status_name = status_obj.salerequeststatusname
        elif master.salerequeststatuscode == 8:
            status_name = "پیگیری"
        elif master.salerequeststatuscode == 1:
            status_name = "ثبت شده"
        else:
            status_name = "نامشخص"
        context["status_name"] = status_name
        context["can_modify"] = _is_sabt_shode_status(status_name)
        context["can_view_shortages"] = _is_shortage_eligible_status(
            master.salerequeststatuscode, status_name
        )

        # 3. Fetch Customer & Visitor Details
        customer = None
        if master.gcustomerid:
            customer = (
                self._customers()
                .filter(gcustomerid=master.gcustomerid)
                .first()
            )
        context["customer"] = customer

        sr_key = _clean_guid_str(
            getattr(master, "gsalerequestmasterid", None)
        ).lower()
        resolved_visitor = _resolve_sale_request_visitors([master]).get(
            sr_key, ""
        )
        context["area_name"] = _customer_areas(self._customers()).get(_clean_guid_str(master.gcustomerid).lower(), ("", "بدون منطقه"))[1]
        context["visitor_name"] = resolved_visitor or "بدون ویزیتور"
        context["has_visitor"] = bool(resolved_visitor)

        # 4. Fetch Sale Request Line Items & Products
        details = list(
            Salerequestdetail.objects.using("plus")
            .filter(gsalerequestmasterid=master.gsalerequestmasterid)
            .order_by("rowid")
        )

        # Batch query Tblkala to prevent N+1 query issue
        kala_ids = _guid_case_variants(d.gkalaid for d in details if d.gkalaid)
        kala_map = {}
        if kala_ids:
            kalas = Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids)
            kala_map = {
                _clean_guid_str(k.gkalaid).lower(): k
                for k in kalas
                if getattr(k, "gkalaid", None)
            }

        items = []
        subtotal = 0
        total_discount = 0

        for d in details:
            kala = kala_map.get(_clean_guid_str(d.gkalaid).lower())
            qty = float(d.quantity or 0)
            price = float(d.unitprice or 0)
            discount = float(d.discount or 0)
            row_total = (qty * price) - discount

            subtotal += qty * price
            total_discount += discount

            items.append(
                {
                    "name": kala.kalaname
                    if kala
                    else (d.descript or "کالای نامشخص"),
                    "code": kala.kalano if kala else "",
                    "unit": kala.vahed1
                    if (kala and kala.vahed1)
                    else (d.descript or "عدد"),
                    "quantity": int(qty) if qty.is_integer() else qty,
                    "unit_price": int(price),
                    "discount": int(discount),
                    "row_total": int(row_total),
                }
            )

        context["items"] = items
        context["subtotal"] = int(subtotal)
        context["total_discount"] = int(total_discount)
        context["total_payable"] = int(subtotal - total_discount)

        return context


class SaleRequestShortagesView(PlusLoginRequiredMixin, View):
    """Strictly read-only view listing shortage items (status != 5) for a Sale Request."""

    template_name = "core/sale_request_shortages.html"
    http_method_names = ["get", "head"]

    def _get_master(self, pk):
        clean_pk = _clean_guid_str(pk)
        if not clean_pk:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")

        master = None
        try:
            master = (
                self._documents(Salerequestmaster)
                .filter(gsalerequestmasterid__iexact=clean_pk)
                .first()
            )
        except DatabaseError:
            master = None

        if not master and clean_pk.isdigit():
            try:
                master = (
                    self._documents(Salerequestmaster)
                    .filter(salerequestmasterid=int(clean_pk))
                    .first()
                )
            except DatabaseError:
                master = None

        if not master:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")
        return master

    def get(self, request, pk, *args, **kwargs):
        master = self._get_master(pk)
        return_to = (request.GET.get("from") or "").strip()

        status_name, _ = _resolve_sale_request_status(master)
        if (
            status_name == "نامشخص"
            and getattr(master, "salerequeststatuscode", None) == 8
        ):
            status_name = "پیگیری"

        if not _is_shortage_eligible_status(
            getattr(master, "salerequeststatuscode", None), status_name
        ):
            messages.error(
                request,
                "مشاهده کسری فقط برای درخواست‌های فروش با وضعیت «پیگیری» مجاز است.",
            )
            if return_to == "dashboard":
                return redirect("core:dashboard")
            if return_to == "list":
                return redirect("core:sale_request_list")
            return redirect(
                "core:sale_request_detail", pk=master.gsalerequestmasterid
            )

        back_url = (
            reverse("core:dashboard") if return_to == "dashboard" else
            reverse("core:sale_request_list")
            if return_to == "list"
            else reverse(
                "core:sale_request_detail",
                kwargs={"pk": master.gsalerequestmasterid},
            )
        )

        # Customer & Visitor
        customer = None
        cust_guid = _clean_guid_str(getattr(master, "gcustomerid", None))
        if cust_guid:
            try:
                customer = (
                    self._customers()
                    .filter(gcustomerid__in=_guid_case_variants([cust_guid]))
                    .first()
                )
            except (DatabaseError, DatabaseOperationForbidden):
                customer = None

        sr_key = _clean_guid_str(
            getattr(master, "gsalerequestmasterid", None)
        ).lower()
        resolved_visitor = _resolve_sale_request_visitors([master]).get(
            sr_key, ""
        )
        visitor_name = resolved_visitor or "بدون ویزیتور"

        # Fetch detail rows belonging to this Sale Request whose status code != 5
        detail_q = Q()
        master_guid = _clean_guid_str(
            getattr(master, "gsalerequestmasterid", None)
        )
        master_int = getattr(master, "salerequestmasterid", None)
        if master_guid:
            detail_q |= Q(
                gsalerequestmasterid__in=_guid_case_variants([master_guid])
            )
        if master_int is not None:
            detail_q |= Q(salerequestmasterid=master_int)

        shortage_details = []
        if detail_q:
            shortage_filter = detail_q & (
                ~Q(salerequestdetailstatuscode=5)
                | Q(salerequestdetailstatuscode__isnull=True)
            )
            raw_details = list(
                Salerequestdetail.objects.using("plus")
                .filter(shortage_filter)
                .order_by("rowid")
            )
            shortage_details = [
                d for d in raw_details if _is_shortage_detail_item(d)
            ]

        # Batch-load products (Tblkala) and detail statuses (Salerequestdetailstatus)
        kala_by_guid = {}
        kala_by_int = {}
        if shortage_details:
            kala_guids = _guid_case_variants(
                getattr(d, "gkalaid", None) for d in shortage_details
            )
            kala_ints = [
                getattr(d, "kalaid", None)
                for d in shortage_details
                if getattr(d, "kalaid", None) is not None
            ]
            kala_q = Q()
            if kala_guids:
                kala_q |= Q(gkalaid__in=kala_guids)
            if kala_ints:
                kala_q |= Q(kalaid__in=kala_ints)
            if kala_q:
                try:
                    for k in Tblkala.objects.using("plus").filter(kala_q):
                        kg = _clean_guid_str(getattr(k, "gkalaid", None)).lower()
                        if kg:
                            kala_by_guid[kg] = k
                        ki = getattr(k, "kalaid", None)
                        if ki is not None:
                            kala_by_int[ki] = k
                except (DatabaseError, DatabaseOperationForbidden):
                    pass

        detail_status_map = {}
        try:
            for ds in Salerequestdetailstatus.objects.using("plus").all():
                code = getattr(ds, "salerequestdetailstatuscode", None)
                name = (getattr(ds, "salerequestdetailstatusname", "") or "").strip()
                if code is not None and name:
                    detail_status_map[int(code)] = name
        except (DatabaseError, DatabaseOperationForbidden, TypeError, ValueError):
            pass

        items = []
        subtotal = 0
        total_discount = 0

        for idx, d in enumerate(shortage_details, start=1):
            d_guid = _clean_guid_str(getattr(d, "gkalaid", None)).lower()
            d_int = getattr(d, "kalaid", None)
            kala = kala_by_guid.get(d_guid) or (
                kala_by_int.get(d_int) if d_int is not None else None
            )

            qty = float(getattr(d, "quantity", None) or 0)
            price = float(getattr(d, "unitprice", None) or 0)
            discount = float(getattr(d, "discount", None) or 0)
            row_total = (qty * price) - discount

            subtotal += qty * price
            total_discount += discount

            raw_mojodi = getattr(d, "kalamojodi", None)
            has_mojodi = raw_mojodi is not None
            mojodi_val = 0
            if has_mojodi:
                mojodi_float = float(raw_mojodi or 0)
                mojodi_val = (
                    int(mojodi_float)
                    if mojodi_float.is_integer()
                    else mojodi_float
                )

            raw_code = getattr(d, "salerequestdetailstatuscode", None)
            code_int = None
            if raw_code is not None:
                try:
                    code_int = int(raw_code)
                except (TypeError, ValueError):
                    code_int = None

            if code_int is not None and code_int in detail_status_map:
                detail_status_name = detail_status_map[code_int]
            elif code_int == 3:
                detail_status_name = "کسری"
            elif code_int is not None:
                detail_status_name = f"وضعیت {code_int}"
            else:
                detail_status_name = "نامشخص"

            descript_text = (getattr(d, "descript", None) or "").strip()
            reason_text = (
                getattr(d, "reasonoknokdesc", None)
                or getattr(d, "okdesc", None)
                or ""
            ).strip()

            items.append(
                {
                    "row_no": getattr(d, "rowid", None) or idx,
                    "name": kala.kalaname
                    if kala
                    else (descript_text or "کالای نامشخص"),
                    "code": kala.kalano if (kala and getattr(kala, "kalano", None)) else "",
                    "unit": kala.vahed1
                    if (kala and getattr(kala, "vahed1", None))
                    else "عدد",
                    "quantity": int(qty) if qty.is_integer() else qty,
                    "has_mojodi": has_mojodi,
                    "kalamojodi": mojodi_val,
                    "unit_price": int(price),
                    "discount": int(discount),
                    "row_total": int(row_total),
                    "detail_status_code": code_int if code_int is not None else raw_code,
                    "detail_status_name": detail_status_name,
                    "description": descript_text,
                    "reason_desc": reason_text,
                }
            )

        style = get_status_style(status_name)
        context = {
            "current_user": getattr(request, "plus_user", None),
            "master": master,
            "customer": customer,
            "visitor_name": visitor_name,
            "has_visitor": bool(resolved_visitor),
            "status_name": status_name,
            "chip_class": style["chip_class"],
            "dot_class": style["dot_class"],
            "items": items,
            "shortage_count": len(items),
            "subtotal": int(subtotal),
            "total_discount": int(total_discount),
            "total_shortage_amount": int(subtotal - total_discount),
            "back_url": back_url,
        }
        return render(request, self.template_name, context)
    

class SaleRequestCreateView(PlusLoginRequiredMixin, TemplateView):
    automatic_visitor_assignment = True
    template_name = "core/sale_request_create.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # 1. Fetch Customers
        customers_queryset = (
            self._customers()
            .values("gcustomerid", "custname", "custno", "mobile", "phone")
            .order_by("custname")
        )
        customers_list = [
            {
                "id": str(c["gcustomerid"]),
                "name": c["custname"] or "",
                "code": c["custno"] or "",
                "phone": c["mobile"] or c["phone"] or "",
            }
            for c in customers_queryset
        ]

        # 2. Fetch Branches
        branches = (
            Branches.objects.using("plus")
            .values("gbranchid", "branchname", "branchcode")
            .order_by("branchname")
        )

        # 3. Fetch Inventories
        inventories = (
            Tblinv.objects.using("plus")
            .values("ginvid", "invname", "invcode")
            .order_by("invname")
        )

        # 4. Fetch Visitors (Deduplicated by GVisitorID)
        visitors_queryset = (
            ViewAllvisitors.objects.using("plus")
            .filter(Q(active=True) | Q(active__isnull=True))
            .values("gvisitorid", "vizitorname", "personname", "vizitorcode")
            .order_by("vizitorname", "personname")
        )
        visitors_list = []
        seen_visitors = set()
        for v in visitors_queryset:
            gid = str(v["gvisitorid"])
            if gid and gid not in seen_visitors:
                seen_visitors.add(gid)
                visitors_list.append(
                    {
                        "id": gid,
                        "name": v["vizitorname"]
                        or v["personname"]
                        or "بدون نام",
                        "code": v["vizitorcode"] or "",
                    }
                )

        # 5. Fetch Prices from Statementprice mapped by gkalaid
        statement_prices_qs = (
            Statementprice.objects.using("plus")
            .filter(gkalaid__isnull=False)
            .values("gkalaid", "price")
            .order_by("-statementpriceid")
        )

        statement_price_map = {}
        for sp in statement_prices_qs:
            gid = str(sp["gkalaid"])
            if (
                gid
                and (gid not in statement_price_map)
                and sp["price"] is not None
            ):
                statement_price_map[gid] = int(sp["price"])

        # 6. Fetch Products (Tblkala) & apply StatementPrice
        products_queryset = (
            Tblkala.objects.using("plus")
            .values("gkalaid", "kalaname", "kalano", "vahed1", "selprice")
            .order_by("kalaname")
        )

        products_list = []
        for p in products_queryset:
            gid = str(p["gkalaid"])

            if gid in statement_price_map:
                final_price = statement_price_map[gid]
            elif p["selprice"] is not None:
                final_price = int(p["selprice"])
            else:
                final_price = 0

            products_list.append(
                {
                    "id": gid,
                    "name": p["kalaname"] or "",
                    "code": p["kalano"] or "",
                    "unit": p["vahed1"] or "عدد",
                    "price": final_price,
                }
            )

        context["customers_json"] = json.dumps(
            customers_list, cls=DjangoJSONEncoder
        )
        context["products_json"] = json.dumps(
            products_list, cls=DjangoJSONEncoder
        )
        context["branches"] = branches
        context["inventories"] = inventories
        context["visitors"] = visitors_list
        context['descriptions'] = self.request.POST.get('descriptions', '') if self.request.method == 'POST' else ''
        return context

    def post(self, request, *args, **kwargs):
        customer_id = request.POST.get("customer_id", "").strip()
        if self._visitor_customer_ids() is not None and not self._customers().filter(
            gcustomerid__iexact=customer_id
        ).exists():
            raise PermissionDenied("دسترسی به این مشتری مجاز نیست.")
        branch_id = request.POST.get("branch_id", "").strip()
        inv_id = request.POST.get("inv_id", "").strip()
        visitor_id = request.POST.get("visitor_id", "").strip()
        product_ids = request.POST.getlist("product_id[]")
        quantities = request.POST.getlist("quantity[]")
        prices = request.POST.getlist("price[]")

        descriptions = request.POST.get('descriptions', '').strip()
        if len(descriptions) > 200:
            messages.error(request, 'توضیحات نمی‌تواند بیشتر از ۲۰۰ نویسه باشد.')
            return self.get(request, *args, **kwargs)

        # 1. Validation
        if not customer_id:
            messages.error(request, "لطفاً مشتری را انتخاب کنید.")
            return self.get(request, *args, **kwargs)

        if not branch_id:
            messages.error(request, "لطفاً شعبه را انتخاب کنید.")
            return self.get(request, *args, **kwargs)

        if not inv_id:
            messages.error(request, "لطفاً انبار را انتخاب کنید.")
            return self.get(request, *args, **kwargs)

        if not visitor_id and is_visitor(request.plus_user):
            messages.error(request, "لطفاً ویزیتور را انتخاب کنید.")
            return self.get(request, *args, **kwargs)

        valid_items = []
        for p_id, qty, prc in zip(product_ids, quantities, prices):
            p_id = p_id.strip()
            if not p_id:
                continue

            try:
                dec_qty = Decimal(str(qty))
                dec_price = Decimal(str(prc))
                if dec_qty <= 0:
                    continue
                valid_items.append(
                    {
                        "product_id": p_id,
                        "quantity": dec_qty,
                        "price": dec_price,
                    }
                )
            except (InvalidOperation, ValueError):
                continue

        if not valid_items:
            messages.error(
                request, "حداقل باید یک کالا با تعداد معتبر انتخاب شود."
            )
            return self.get(request, *args, **kwargs)

        # 2. Database Insertion with Atomic Transaction
        try:
            with transaction.atomic(using="plus"):
                today_jalali = jdatetime.date.today()
                jalali_date_str = today_jalali.strftime("%Y/%m/%d")
                acc_year = today_jalali.year
                current_time_str = datetime.now().strftime("%H:%M:%S")

                # Fetch visitor details safely using .values()
                visitor_data = (
                    ViewAllvisitors.objects.using("plus")
                    .filter(gvisitorid__iexact=visitor_id)
                    .values("visitorid", "poorsant")
                    .first()
                ) if visitor_id else None

                visitor_int_id = (
                    visitor_data.get("visitorid") if visitor_data else None
                )
                visitor_poorsant = (
                    visitor_data.get("poorsant")
                    if (
                        visitor_data
                        and visitor_data.get("poorsant") is not None
                    )
                    else Decimal("0.00")
                )

                # Next Sale Request Number
                last_sale_request = (
                    Salerequestmaster.objects.using("plus")
                    .filter(accyear=acc_year)
                    .order_by("-salerequestno")
                    .values("salerequestno")
                    .first()
                )

                last_no = (
                    last_sale_request.get("salerequestno")
                    if last_sale_request
                    else None
                )
                if last_no and str(last_no).isdigit():
                    next_sale_request_no = f"{int(last_no) + 1:06d}"
                else:
                    next_sale_request_no = "000001"

                master_guid = str(uuid.uuid4()).upper()
                current_user_gucode = request.session.get("user_id")

                # A. Create Master Record
                master = self._documents(Salerequestmaster).create(
                    salerequestno=next_sale_request_no,
                    atfno=next_sale_request_no,                # Same as SaleRequestNo
                    receipttypecode=1,                         # 1
                    typesalecode=7,                            # 7
                    transferlocationcode=3,                    # 3
                    ispersonal=False,                          # 0 (False for bit/boolean)
                    salerequestdate=jalali_date_str,
                    createddate=jalali_date_str,
                    createdtime=current_time_str,
                    tahvildate=jalali_date_str,
                    accyear=acc_year,
                    gsalerequestmasterid=master_guid,
                    gcustomerid=customer_id,
                    descriptions=descriptions,
                    gbranchid=branch_id,
                    ginvid=inv_id,
                    visitorid=visitor_int_id,
                    gcreatedby=current_user_gucode,
                    forcevat=True,
                    salerequesttypecode=1,
                    salerequeststatuscode=1,
                    currencyrate=Decimal("1.0000"),
                )

                generated_master_id = master.salerequestmasterid

                if visitor_id:
                    # B. Create SaleRequestToVisitor Record
                    max_visitor_rel_id = (
                        Salerequesttovisitor.objects.using("plus").aggregate(
                            max_id=Max("salerequesttovisitorid")
                        )["max_id"]
                        or 0
                    )
                    next_visitor_rel_id = max_visitor_rel_id + 1
                    srv_guid = str(uuid.uuid4()).upper()

                    srv_fields = {f.name for f in Salerequesttovisitor._meta.get_fields()}
                    srv_kwargs = {
                        "salerequesttovisitorid": next_visitor_rel_id,
                        "gsalerequesttovisitorid": srv_guid,
                        "gvisitorid": visitor_id,
                        "porsant": visitor_poorsant,
                    }

                    if "gsalerequestmasterid" in srv_fields:
                        srv_kwargs["gsalerequestmasterid"] = master_guid
                    if "gsalerequestid" in srv_fields:
                        srv_kwargs["gsalerequestid"] = master_guid

                    if "salerequestmasterid" in srv_fields:
                        srv_kwargs["salerequestmasterid"] = generated_master_id
                    if "salerequestid" in srv_fields:
                        srv_kwargs["salerequestid"] = generated_master_id

                    if "visitorid" in srv_fields and visitor_int_id:
                        srv_kwargs["visitorid"] = visitor_int_id

                    Salerequesttovisitor.objects.using("plus").create(**srv_kwargs)

                # C. Create Detail Line Items
                detail_instances = []
                for index, item in enumerate(valid_items, start=1):
                    detail_guid = str(uuid.uuid4()).upper()
                    unique_id = str(uuid.uuid4()).upper()

                    detail = Salerequestdetail(
                        salerequestmasterid=generated_master_id,
                        gsalerequestmasterid=master_guid,
                        gsalerequestdetailid=detail_guid,
                        uniqueid=unique_id,
                        gkalaid=item["product_id"],
                        quantity=item["quantity"],
                        unitprice=item["price"],
                        salerequestdetailstatuscode=1,
                        canchangeaward=False,
                        currencyrate=Decimal("1.0000"),
                        currencyprice=item["price"],
                        rowid=index,
                        kalamojodi=Decimal("0"),
                    )
                    detail_instances.append(detail)

                # Bulk insert items
                Salerequestdetail.objects.using("plus").bulk_create(
                    detail_instances
                )

            return redirect("core:sale_request_list")

        except Exception as e:
            messages.error(request, f"خطا در ثبت درخواست فروش: {str(e)}")
            return self.get(request, *args, **kwargs)


def _consolidate_sale_request_items(raw_items):
    """Merge duplicate product rows by summing quantities while preserving order."""
    merged = {}
    ordered_keys = []
    for item in raw_items:
        p_id = str(item["product_id"]).strip()
        key = p_id.lower()
        if key not in merged:
            merged[key] = {
                "product_id": p_id,
                "quantity": item["quantity"],
                "price": item["price"],
            }
            ordered_keys.append(key)
        else:
            merged[key]["quantity"] += item["quantity"]
            merged[key]["price"] = item["price"]
    return [merged[k] for k in ordered_keys]


class SaleRequestEditView(SaleRequestCreateView):
    template_name = "core/sale_request_create.html"

    def _get_master(self, pk):
        clean_pk = str(pk or "").strip()
        if not clean_pk:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")

        master = (
            self._documents(Salerequestmaster)
            .filter(gsalerequestmasterid__iexact=clean_pk)
            .first()
        )
        if not master and clean_pk.isdigit():
            master = (
                self._documents(Salerequestmaster)
                .filter(salerequestmasterid=int(clean_pk))
                .first()
            )
        if not master:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")
        return master

    def _resolve_existing_visitor_guid(self, master):
        master_guid = str(getattr(master, "gsalerequestmasterid", "") or "").strip()
        try:
            if master_guid:
                srv = (
                    Salerequesttovisitor.objects.using("plus")
                    .filter(gsalerequestid__iexact=master_guid)
                    .first()
                )
                if srv and getattr(srv, "gvisitorid", None):
                    return str(srv.gvisitorid).strip()
            if getattr(master, "salerequestmasterid", None):
                srv = (
                    Salerequesttovisitor.objects.using("plus")
                    .filter(salerequestid=master.salerequestmasterid)
                    .first()
                )
                if srv and getattr(srv, "gvisitorid", None):
                    return str(srv.gvisitorid).strip()
        except DatabaseError:
            pass

        if getattr(master, "visitorid", None) is not None:
            try:
                vis_row = (
                    ViewAllvisitors.objects.using("plus")
                    .filter(visitorid=master.visitorid)
                    .values("gvisitorid")
                    .first()
                )
                if vis_row and vis_row.get("gvisitorid"):
                    return str(vis_row["gvisitorid"]).strip()
            except DatabaseError:
                pass
        return ""

    def _match_canonical_id(self, candidate_id, choices, id_key):
        if not candidate_id:
            return ""
        target = str(candidate_id).strip().lower()
        for ch in choices:
            raw_val = ch.get(id_key) if isinstance(ch, dict) else getattr(ch, id_key, "")
            if raw_val and str(raw_val).strip().lower() == target:
                return str(raw_val).strip()
        return str(candidate_id).strip()

    def _build_edit_context(
        self,
        master,
        return_to="",
        submitted_data=None,
    ):
        context = super().get_context_data()
        branches_list = list(context["branches"])
        inventories_list = list(context["inventories"])
        visitors_list = list(context["visitors"])

        if submitted_data is not None:
            raw_branch_id = submitted_data.get("branch_id", "")
            raw_inv_id = submitted_data.get("inv_id", "")
            raw_visitor_id = submitted_data.get("visitor_id", "")
            raw_customer_id = submitted_data.get("customer_id", "")
        else:
            raw_branch_id = getattr(master, "gbranchid", "") or ""
            raw_inv_id = getattr(master, "ginvid", "") or ""
            raw_visitor_id = self._resolve_existing_visitor_guid(master)
            raw_customer_id = getattr(master, "gcustomerid", "") or ""

        # Ensure existing visitor is selectable even if currently inactive
        if raw_visitor_id and not any(
            str(v["id"]).strip().lower() == str(raw_visitor_id).strip().lower()
            for v in visitors_list
        ):
            try:
                extra_vis = (
                    ViewAllvisitors.objects.using("plus")
                    .filter(gvisitorid__iexact=str(raw_visitor_id).strip())
                    .values("gvisitorid", "vizitorname", "personname", "vizitorcode")
                    .first()
                )
                if extra_vis and extra_vis.get("gvisitorid"):
                    visitors_list.append(
                        {
                            "id": str(extra_vis["gvisitorid"]),
                            "name": extra_vis.get("vizitorname")
                            or extra_vis.get("personname")
                            or "بدون نام",
                            "code": extra_vis.get("vizitorcode") or "",
                        }
                    )
            except DatabaseError:
                pass

        selected_branch_id = self._match_canonical_id(
            raw_branch_id, branches_list, "gbranchid"
        )
        selected_inv_id = self._match_canonical_id(
            raw_inv_id, inventories_list, "ginvid"
        )
        selected_visitor_id = self._match_canonical_id(
            raw_visitor_id, visitors_list, "id"
        )

        # Initial Customer payload
        initial_customer = None
        if raw_customer_id:
            cust_obj = (
                self._customers()
                .filter(gcustomerid__iexact=str(raw_customer_id).strip())
                .first()
            )
            if cust_obj:
                initial_customer = {
                    "id": str(cust_obj.gcustomerid),
                    "name": cust_obj.custname or "",
                    "code": cust_obj.custno or "",
                    "phone": cust_obj.mobile or cust_obj.phone or "",
                }

        # Initial Product Line Items payload
        initial_items = []
        if submitted_data is not None and "items" in submitted_data:
            submitted_items = submitted_data["items"]
            kala_ids = list(
                {
                    variant
                    for it in submitted_items
                    if it.get("product_id")
                    for variant in (
                        str(it["product_id"]).strip(),
                        str(it["product_id"]).strip().upper(),
                        str(it["product_id"]).strip().lower(),
                    )
                }
            )
            kala_map = {}
            if kala_ids:
                for k in Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids):
                    if k.gkalaid:
                        kala_map[str(k.gkalaid).strip().lower()] = k
            for it in submitted_items:
                pid = str(it["product_id"]).strip()
                kala = kala_map.get(pid.lower())
                qty_val = float(it["quantity"])
                initial_items.append(
                    {
                        "id": str(kala.gkalaid) if kala else pid,
                        "name": kala.kalaname if kala else "",
                        "code": kala.kalano if kala else "",
                        "unit": (kala.vahed1 if (kala and kala.vahed1) else "عدد"),
                        "quantity": int(qty_val) if qty_val.is_integer() else qty_val,
                        "price": int(it["price"]),
                    }
                )
        else:
            master_guid = str(getattr(master, "gsalerequestmasterid", "") or "").strip()
            details = list(
                Salerequestdetail.objects.using("plus")
                .filter(gsalerequestmasterid__iexact=master_guid)
                .order_by("rowid")
            )
            kala_ids = list(
                {
                    variant
                    for d in details
                    if d.gkalaid
                    for variant in (
                        str(d.gkalaid).strip(),
                        str(d.gkalaid).strip().upper(),
                        str(d.gkalaid).strip().lower(),
                    )
                }
            )
            kala_map = {}
            if kala_ids:
                for k in Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids):
                    if k.gkalaid:
                        kala_map[str(k.gkalaid).strip().lower()] = k

            for d in details:
                raw_kid = str(d.gkalaid or "").strip()
                kala = kala_map.get(raw_kid.lower())
                qty_val = float(d.quantity or 0)
                initial_items.append(
                    {
                        "id": str(kala.gkalaid) if kala else raw_kid,
                        "name": kala.kalaname
                        if kala
                        else (d.descript or "کالای نامشخص"),
                        "code": kala.kalano if kala else "",
                        "unit": kala.vahed1 if (kala and kala.vahed1) else "عدد",
                        "quantity": int(qty_val) if qty_val.is_integer() else qty_val,
                        "price": int(d.unitprice or 0),
                    }
                )

        back_url = (
            reverse("core:sale_request_list")
            if return_to == "list"
            else reverse(
                "core:sale_request_detail",
                kwargs={"pk": master.gsalerequestmasterid},
            )
        )

        context.update(
            {
                "descriptions": submitted_data.get("descriptions", "") if submitted_data is not None else (master.descriptions or ""),
                "is_edit": True,
                "master": master,
                "branches": branches_list,
                "inventories": inventories_list,
                "visitors": visitors_list,
                "selected_branch_id": selected_branch_id,
                "selected_inv_id": selected_inv_id,
                "selected_visitor_id": selected_visitor_id,
                "initial_customer": initial_customer,
                "initial_customer_json": json.dumps(
                    initial_customer, ensure_ascii=False, cls=DjangoJSONEncoder
                ),
                "initial_items_json": json.dumps(
                    initial_items, ensure_ascii=False, cls=DjangoJSONEncoder
                ),
                "return_to": return_to,
                "back_url": back_url,
            }
        )
        return context

    def get(self, request, pk, *args, **kwargs):
        master = self._get_master(pk)
        _, can_modify = _resolve_sale_request_status(master)
        if not can_modify:
            messages.error(
                request,
                "فقط درخواست‌های فروش با وضعیت «ثبت شده» قابل ویرایش هستند.",
            )
            return redirect(
                "core:sale_request_detail", pk=master.gsalerequestmasterid
            )

        return_to = (request.GET.get("from") or "").strip()
        context = self._build_edit_context(master, return_to=return_to)
        return render(request, self.template_name, context)

    def post(self, request, pk, *args, **kwargs):
        master = self._get_master(pk)
        _, can_modify = _resolve_sale_request_status(master)
        if not can_modify:
            messages.error(
                request,
                "فقط درخواست‌های فروش با وضعیت «ثبت شده» قابل ویرایش هستند.",
            )
            return redirect(
                "core:sale_request_detail", pk=master.gsalerequestmasterid
            )

        return_to = (
            request.POST.get("return_to") or request.GET.get("from") or ""
        ).strip()
        customer_id = request.POST.get("customer_id", "").strip()
        if self._visitor_customer_ids() is not None and not self._customers().filter(
            gcustomerid__iexact=customer_id
        ).exists():
            raise PermissionDenied("دسترسی به این مشتری مجاز نیست.")
        branch_id = request.POST.get("branch_id", "").strip()
        inv_id = request.POST.get("inv_id", "").strip()
        visitor_id = request.POST.get("visitor_id", "").strip()
        product_ids = request.POST.getlist("product_id[]")
        quantities = request.POST.getlist("quantity[]")
        prices = request.POST.getlist("price[]")

        valid_items = []
        for p_id, qty, prc in zip(product_ids, quantities, prices):
            p_id = p_id.strip()
            if not p_id:
                continue
            try:
                dec_qty = Decimal(str(qty))
                dec_price = Decimal(str(prc))
                if dec_qty <= 0:
                    continue
                valid_items.append(
                    {
                        "product_id": p_id,
                        "quantity": dec_qty,
                        "price": dec_price,
                    }
                )
            except (InvalidOperation, ValueError):
                continue

        descriptions = request.POST.get("descriptions", master.descriptions or "").strip()
        submitted_snapshot = {
            "descriptions": descriptions,
            "customer_id": customer_id,
            "branch_id": branch_id,
            "inv_id": inv_id,
            "visitor_id": visitor_id,
            "items": valid_items,
        }

        validation_error = None
        if len(descriptions) > 200:
            validation_error = "توضیحات نمی‌تواند بیشتر از ۲۰۰ نویسه باشد."
        elif not customer_id:
            validation_error = "لطفاً مشتری را انتخاب کنید."
        elif not branch_id:
            validation_error = "لطفاً شعبه را انتخاب کنید."
        elif not inv_id:
            validation_error = "لطفاً انبار را انتخاب کنید."
        elif not visitor_id and is_visitor(request.plus_user):
            validation_error = "لطفاً ویزیتور را انتخاب کنید."
        elif not valid_items:
            validation_error = "حداقل باید یک کالا با تعداد معتبر انتخاب شود."

        if validation_error:
            messages.error(request, validation_error)
            context = self._build_edit_context(
                master,
                return_to=return_to,
                submitted_data=submitted_snapshot,
            )
            return render(request, self.template_name, context)

        merged_items = _consolidate_sale_request_items(valid_items)

        try:
            with transaction.atomic(using="plus"):
                today_jalali = jdatetime.date.today()
                jalali_date_str = today_jalali.strftime("%Y/%m/%d")
                current_time_str = datetime.now().strftime("%H:%M:%S")
                current_user_gucode = request.session.get("user_id")

                visitor_data = (
                    ViewAllvisitors.objects.using("plus")
                    .filter(gvisitorid__iexact=visitor_id)
                    .values("visitorid", "poorsant")
                    .first()
                ) if visitor_id else None
                visitor_int_id = (
                    visitor_data.get("visitorid") if visitor_data else None
                )
                visitor_poorsant = (
                    visitor_data.get("poorsant")
                    if (
                        visitor_data
                        and visitor_data.get("poorsant") is not None
                    )
                    else Decimal("0.00")
                )

                master_guid = str(master.gsalerequestmasterid).strip()
                master_int_id = getattr(master, "salerequestmasterid", None)

                # A. Update Master Record
                master.descriptions = descriptions
                master.gcustomerid = customer_id
                master.gbranchid = branch_id
                master.ginvid = inv_id
                master.visitorid = visitor_int_id
                master.glastupdatedby = current_user_gucode
                master.lastupdateddate = jalali_date_str
                master.lastupdatedtime = current_time_str
                master.save(
                    using="plus",
                    update_fields=[
                        "descriptions",
                        "gcustomerid",
                        "gbranchid",
                        "ginvid",
                        "visitorid",
                        "glastupdatedby",
                        "lastupdateddate",
                        "lastupdatedtime",
                    ],
                )

                # B. Update or Create SaleRequestToVisitor
                srv_q = Q(gsalerequestid__iexact=master_guid)
                if master_int_id is not None:
                    srv_q |= Q(salerequestid=master_int_id)

                if not visitor_id:
                    Salerequesttovisitor.objects.using("plus").filter(srv_q).delete()
                else:
                    updated_srv_count = (
                        Salerequesttovisitor.objects.using("plus")
                        .filter(srv_q)
                        .update(
                            gvisitorid=visitor_id,
                            visitorid=visitor_int_id,
                            porsant=visitor_poorsant,
                        )
                    )
                    if not updated_srv_count:
                        Salerequesttovisitor.objects.using("plus").create(
                            gsalerequesttovisitorid=str(uuid.uuid4()).upper(),
                            gsalerequestid=master_guid,
                            salerequestid=master_int_id,
                            gvisitorid=visitor_id,
                            visitorid=visitor_int_id,
                            porsant=visitor_poorsant,
                        )

                # C. Replace SaleRequestDetail Line Items
                detail_q = Q(gsalerequestmasterid__iexact=master_guid)
                if master_int_id is not None:
                    detail_q |= Q(salerequestmasterid=master_int_id)
                Salerequestdetail.objects.using("plus").filter(detail_q).delete()

                detail_instances = []
                for index, item in enumerate(merged_items, start=1):
                    detail_instances.append(
                        Salerequestdetail(
                            salerequestmasterid=master_int_id,
                            gsalerequestmasterid=master_guid,
                            gsalerequestdetailid=str(uuid.uuid4()).upper(),
                            uniqueid=str(uuid.uuid4()).upper(),
                            gkalaid=item["product_id"],
                            quantity=item["quantity"],
                            unitprice=item["price"],
                            salerequestdetailstatuscode=1,
                            canchangeaward=False,
                            currencyrate=Decimal("1.0000"),
                            currencyprice=item["price"],
                            rowid=index,
                            kalamojodi=Decimal("0"),
                        )
                    )

                Salerequestdetail.objects.using("plus").bulk_create(
                    detail_instances
                )

            messages.success(
                request,
                f"درخواست فروش شماره {master.salerequestno} با موفقیت ویرایش شد.",
            )
            if return_to == "list":
                return redirect("core:sale_request_list")
            return redirect(
                "core:sale_request_detail", pk=master.gsalerequestmasterid
            )

        except Exception as exc:
            messages.error(request, f"خطا در ویرایش درخواست فروش: {str(exc)}")
            context = self._build_edit_context(
                master,
                return_to=return_to,
                submitted_data=submitted_snapshot,
            )
            return render(request, self.template_name, context)


class SaleRequestDeleteView(PlusLoginRequiredMixin, View):
    def _get_master(self, pk):
        clean_pk = str(pk or "").strip()
        if not clean_pk:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")

        master = (
            self._documents(Salerequestmaster)
            .filter(gsalerequestmasterid__iexact=clean_pk)
            .first()
        )
        if not master and clean_pk.isdigit():
            master = (
                self._documents(Salerequestmaster)
                .filter(salerequestmasterid=int(clean_pk))
                .first()
            )
        if not master:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")
        return master

    def get(self, request, pk, *args, **kwargs):
        return redirect("core:sale_request_detail", pk=pk)

    def post(self, request, pk, *args, **kwargs):
        master = self._get_master(pk)
        _, can_modify = _resolve_sale_request_status(master)
        if not can_modify:
            messages.error(
                request,
                "فقط درخواست‌های فروش با وضعیت «ثبت شده» قابل حذف هستند.",
            )
            return redirect(
                "core:sale_request_detail", pk=master.gsalerequestmasterid
            )

        req_no = master.salerequestno or ""
        master_guid = str(master.gsalerequestmasterid).strip()
        master_int_id = getattr(master, "salerequestmasterid", None)

        try:
            with transaction.atomic(using="plus"):
                detail_q = Q(gsalerequestmasterid__iexact=master_guid)
                if master_int_id is not None:
                    detail_q |= Q(salerequestmasterid=master_int_id)
                Salerequestdetail.objects.using("plus").filter(detail_q).delete()

                srv_q = Q(gsalerequestid__iexact=master_guid)
                if master_int_id is not None:
                    srv_q |= Q(salerequestid=master_int_id)
                Salerequesttovisitor.objects.using("plus").filter(srv_q).delete()

                master.delete(using="plus")

            messages.success(
                request,
                f"درخواست فروش شماره {req_no} با موفقیت حذف شد.",
            )
            return redirect("core:sale_request_list")

        except Exception as exc:
            messages.error(request, f"خطا در حذف درخواست فروش: {str(exc)}")
            return redirect(
                "core:sale_request_detail", pk=master.gsalerequestmasterid
            )


class OfflineView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/offline.html"


class SaleRequestPDFView(PlusLoginRequiredMixin, View):
    def get(self, request, pk=None, *args, **kwargs):
        sale_request_id = pk or request.GET.get("id")
        if not sale_request_id:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")

        # 1. Fetch Master Record
        master = (
            self._documents(Salerequestmaster)
            .filter(gsalerequestmasterid=sale_request_id)
            .first()
        )
        if not master:
            raise Http404("درخواست فروش مورد نظر یافت نشد.")

        # 2. Fetch Customer Info
        customer = None
        if master.gcustomerid:
            customer = (
                self._customers()
                .filter(gcustomerid=master.gcustomerid)
                .first()
            )

        # 3. Fetch Line Items & Products
        details = (
            Salerequestdetail.objects.using("plus")
            .filter(gsalerequestmasterid=master.gsalerequestmasterid)
            .order_by("rowid")
        )

        kala_ids = [d.gkalaid for d in details if d.gkalaid]
        kala_map = {}
        if kala_ids:
            kalas = Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids)
            kala_map = {k.gkalaid: k for k in kalas}

        items = []
        total_quantity = 0
        subtotal = 0
        total_discount = 0

        for idx, d in enumerate(details, start=1):
            kala = kala_map.get(d.gkalaid)
            qty = float(d.quantity or 0)
            price = float(d.unitprice or 0)
            discount = float(d.discount or 0)
            gross = qty * price
            row_total = gross - discount

            total_quantity += qty
            subtotal += gross
            total_discount += discount

            items.append({
                "row_no": idx,
                "name": kala.kalaname if kala else (d.descript or "کالای نامشخص"),
                "quantity": int(qty) if qty.is_integer() else qty,
                "unit": kala.vahed1 if (kala and kala.vahed1) else "عدد",
                "unit_price": int(price),
                "discount": int(discount),
                "row_total": int(row_total),
            })

        payable = subtotal - total_discount

        # 4. Read & Encode Logo to Base64
        logo_base64 = ""
        logo_path = finders.find("images/logo.png")
        if not logo_path:
            alt_path = os.path.join(settings.BASE_DIR, "static", "images", "logo.png")
            if os.path.exists(alt_path):
                logo_path = alt_path

        if logo_path and os.path.exists(logo_path):
            with open(logo_path, "rb") as image_file:
                logo_base64 = base64.b64encode(image_file.read()).decode("utf-8")

        sale_request_no = master.salerequestno or "sale_request"
        cust_name = customer.custname if (customer and customer.custname) else (master.requestman or "")
        filename = f"درخواست فروش {cust_name} شماره {sale_request_no}.pdf".strip()

        context = {
            "master": master,
            "customer": customer,
            "items": items,
            "total_quantity": int(total_quantity) if isinstance(total_quantity, float) and total_quantity.is_integer() else total_quantity,
            "subtotal": int(subtotal),
            "total_discount": int(total_discount),
            "payable": int(payable),
            "logo_base64": logo_base64,
            "seller_name": "رهجو پلاس",
            "seller_phone": "",
            "seller_address": "",
            "bank_card": "۶۲۱۹۸۶۱۰۹۲۳۹۹۴۲۶",
            "bank_sheba": "IR۵۲۰۵۶۰۲۱۳۷۸۰۰۰۵۳۱۱۸۰۰۰۰۱",
            "bank_owner": "خانم سپیده جیحانی",
            "bank_name": "بانک سامان",
            "pdf_filename": filename,
        }

        # 5. Render Server-Side HTML for jsPDF
        return render(request, "core/sale_request_pdf.html", context)


def _load_logo_base64():
    logo_path = finders.find("images/logo.png")
    if not logo_path:
        alt_path = os.path.join(settings.BASE_DIR, "static", "images", "logo.png")
        if os.path.exists(alt_path):
            logo_path = alt_path

    if logo_path and os.path.exists(logo_path):
        with open(logo_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode("utf-8")
    return ""


class PreFactorListView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/pre_factor_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        customer_areas = _customer_areas(self._customers())
        query = self.request.GET.get("q", "").strip()
        status_filter = self.request.GET.get("status", "all").strip()

        # 1. Fetch all available PreFactor statuses from PreFactorDetailStatus
        try:
            statuses = list(
                Prefactordetailstatus.objects.using("plus")
                .all()
                .order_by("prefactordetailstatuscode")
            )
            status_map = {
                s.prefactordetailstatuscode: s.prefactordetailstatusname
                for s in statuses
            }
        except DatabaseError:
            statuses = []
            status_map = {}

        # 2. Fetch Sale Pre-Factors QuerySet (exclude purchase pre-factors where IsBuy=1)
        pre_factors_qs = (
            self._documents(Prefactormaster)
            .filter(Q(isbuy=False) | Q(isbuy__isnull=True))
            .order_by("-prefactordate", "-prefactorno")
        )

        if status_filter != "all" and status_filter.lstrip("-").isdigit():
            selected_code = int(status_filter)
            status_q = Q(prefactorstatuscode=selected_code)
            try:
                detail_master_ids = _guid_case_variants(
                    Prefactordetail.objects.using("plus")
                    .filter(prefactordetailstatuscode=selected_code)
                    .values_list("gprefactormasterid", flat=True)
                    .distinct()
                )
                if detail_master_ids:
                    status_q |= Q(gprefactormasterid__in=detail_master_ids)
            except DatabaseError:
                pass
            pre_factors_qs = pre_factors_qs.filter(status_q)

        pre_factors_list = list(pre_factors_qs)

        # 3. Batch Fetch Customer Names, Visitor Names & Totals/Detail Statuses (No N+1)
        customer_ids = _guid_case_variants(
            pf.gcustomerid for pf in pre_factors_list if pf.gcustomerid
        )
        customer_map = {}
        if customer_ids:
            customers = self._customers().filter(
                gcustomerid__in=customer_ids
            )
            customer_map = {
                str(c.gcustomerid).strip().lower(): c.custname
                for c in customers
                if c.gcustomerid
            }

        visitor_map = _resolve_pre_factor_visitors(pre_factors_list)

        pf_totals_map = {}
        pf_detail_status_map = {}
        pf_master_guids = _guid_case_variants(
            pf.gprefactormasterid
            for pf in pre_factors_list
            if getattr(pf, "gprefactormasterid", None)
        )
        if pf_master_guids:
            try:
                pf_agg_rows = (
                    Prefactordetail.objects.using("plus")
                    .filter(gprefactormasterid__in=pf_master_guids)
                    .values("gprefactormasterid")
                    .annotate(
                        line_net=Sum(
                            (F("quantity") * F("unitprice"))
                            - Coalesce(F("discount"), Value(0)),
                            output_field=DecimalField(),
                        ),
                        detail_status=Max("prefactordetailstatuscode"),
                    )
                )
                for row in pf_agg_rows:
                    if not isinstance(row, dict):
                        continue
                    key = str(row.get("gprefactormasterid") or "").strip().lower()
                    if not key:
                        continue
                    pf_totals_map[key] = pf_totals_map.get(key, Decimal("0")) + Decimal(
                        str(row.get("line_net") or 0)
                    )
                    if row.get("detail_status") is not None and key not in pf_detail_status_map:
                        pf_detail_status_map[key] = row["detail_status"]
            except DatabaseError:
                pass

        # 4. Construct Final Data List
        pre_factors = []
        for pf in pre_factors_list:
            cust_key = (
                str(pf.gcustomerid).strip().lower() if pf.gcustomerid else ""
            )
            customer_name = (
                customer_map.get(cust_key)
                or pf.requestman
                or "مشتری نامشخص"
            )
            pf_key = (
                str(pf.gprefactormasterid).strip().lower()
                if getattr(pf, "gprefactormasterid", None)
                else ""
            )
            resolved_visitor = visitor_map.get(pf_key, "")
            visitor_name = resolved_visitor or "بدون ویزیتور"
            total_amount = int(pf_totals_map.get(pf_key, Decimal("0")))

            pf_no = pf.prefactorno or ""
            if (
                query
                and query not in pf_no
                and query not in customer_name
                and query not in visitor_name
            ):
                continue

            master_code = getattr(pf, "prefactorstatuscode", None)
            detail_code = pf_detail_status_map.get(pf_key)
            if master_code is not None and master_code in status_map:
                effective_status_code = master_code
            elif detail_code is not None and detail_code in status_map:
                effective_status_code = detail_code
            else:
                effective_status_code = (
                    master_code if master_code is not None else detail_code
                )

            status_name = status_map.get(effective_status_code, "ثبت شده")
            style = get_status_style(status_name)

            pre_factors.append(
                {
                    "id": pf.gprefactormasterid,
                    "branch_id": _clean_guid_str(getattr(pf, "gbranchid", None)).lower(),
                    "number": pf_no,
                    "date": pf.prefactordate or pf.createddate or "-",
                    "area_id": customer_areas.get(_clean_guid_str(pf.gcustomerid).lower(), ("", "بدون منطقه"))[0],
                    "area_name": customer_areas.get(_clean_guid_str(pf.gcustomerid).lower(), ("", "بدون منطقه"))[1],
                    "customer_name": customer_name,
                    "visitor_name": visitor_name,
                    "has_visitor": bool(resolved_visitor),
                    "total_amount": total_amount,
                    "status_code": effective_status_code,
                    "can_approve": not is_visitor(self.request.plus_user) and pf.prefactorstatuscode == 1 and not pf.isbuy and guid(pf.gorderstockid) in ('', '00000000-0000-0000-0000-000000000000'),
                    "can_stock": not is_visitor(self.request.plus_user) and pf.prefactorstatuscode == 2 and not pf.isbuy and guid(pf.gorderstockid) in ('', '00000000-0000-0000-0000-000000000000'),
                    "status_name": status_name,
                    "chip_class": style["chip_class"],
                    "dot_class": style["dot_class"],
                }
            )

        context["pre_factors"] = pre_factors
        context["statuses"] = _sales_status_tabs(statuses, "prefactordetailstatuscode", "prefactordetailstatusname", prefactor=True)
        context["current_status"] = status_filter
        context["query"] = query
        _document_filters(self.request, context, "pre_factors")
        return context


class PreFactorDetailView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/pre_factor_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        pre_factor_id = self.kwargs.get("pk") or self.request.GET.get("id")

        if pre_factor_id:
            master = (
                self._documents(Prefactormaster)
                .filter(gprefactormasterid__iexact=str(pre_factor_id).strip())
                .first()
            )
        else:
            master = (
                self._documents(Prefactormaster)
                .filter(Q(isbuy=False) | Q(isbuy__isnull=True))
                .order_by("-prefactordate", "-prefactorno")
                .first()
            )

        if not master:
            context["pre_factor_found"] = False
            return context

        context["pre_factor_found"] = True
        context["master"] = master

        # 2. Fetch Customer & Visitor Details
        customer = None
        if master.gcustomerid:
            customer = (
                self._customers()
                .filter(gcustomerid__iexact=str(master.gcustomerid).strip())
                .first()
            )
        context["customer"] = customer

        pf_key = (
            str(master.gprefactormasterid).strip().lower()
            if getattr(master, "gprefactormasterid", None)
            else ""
        )
        resolved_visitor = _resolve_pre_factor_visitors([master]).get(
            pf_key, ""
        )
        context["area_name"] = _customer_areas(self._customers()).get(_clean_guid_str(master.gcustomerid).lower(), ("", "بدون منطقه"))[1]
        context["visitor_name"] = resolved_visitor or "بدون ویزیتور"
        context["has_visitor"] = bool(resolved_visitor)

        # 3. Fetch PreFactor Line Items & Products
        details = list(
            Prefactordetail.objects.using("plus")
            .filter(
                gprefactormasterid__iexact=str(
                    master.gprefactormasterid
                ).strip()
            )
            .order_by("rowid")
        )

        # 4. Fetch Status from PreFactorDetailStatus (master code or first detail row code)
        status_name = "ثبت شده"
        candidate_codes = []
        if getattr(master, "prefactorstatuscode", None) is not None:
            candidate_codes.append(master.prefactorstatuscode)
        for d in details:
            d_code = getattr(d, "prefactordetailstatuscode", None)
            if d_code is not None and d_code not in candidate_codes:
                candidate_codes.append(d_code)

        for code in candidate_codes:
            try:
                status_obj = (
                    Prefactordetailstatus.objects.using("plus")
                    .filter(prefactordetailstatuscode=code)
                    .first()
                )
                if status_obj and getattr(
                    status_obj, "prefactordetailstatusname", None
                ):
                    status_name = status_obj.prefactordetailstatusname
                    break
            except DatabaseError:
                break
        context["status_name"] = status_name

        kala_ids = list(
            {
                variant
                for d in details
                if d.gkalaid
                for variant in (
                    str(d.gkalaid).strip(),
                    str(d.gkalaid).strip().upper(),
                    str(d.gkalaid).strip().lower(),
                )
            }
        )
        kala_map = {}
        if kala_ids:
            kalas = Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids)
            kala_map = {
                str(k.gkalaid).strip().lower(): k
                for k in kalas
                if k.gkalaid
            }

        items = []
        subtotal = 0
        total_discount = 0

        for d in details:
            kala_key = str(d.gkalaid).strip().lower() if d.gkalaid else ""
            kala = kala_map.get(kala_key)
            qty = float(d.quantity or 0)
            price = float(d.unitprice or 0)
            discount = float(d.discount or 0)
            row_total = (qty * price) - discount

            subtotal += qty * price
            total_discount += discount

            items.append(
                {
                    "name": kala.kalaname
                    if kala
                    else (d.descript or "کالای نامشخص"),
                    "code": kala.kalano if kala else "",
                    "unit": kala.vahed1
                    if (kala and kala.vahed1)
                    else (d.descript or "عدد"),
                    "quantity": int(qty) if qty.is_integer() else qty,
                    "unit_price": int(price),
                    "discount": int(discount),
                    "row_total": int(row_total),
                }
            )

        context["items"] = items
        context["subtotal"] = int(subtotal)
        context["total_discount"] = int(total_discount)
        context["total_payable"] = int(subtotal - total_discount)

        return context


class PreFactorPDFView(PlusLoginRequiredMixin, View):
    def get(self, request, pk=None, *args, **kwargs):
        pre_factor_id = pk or request.GET.get("id")
        if not pre_factor_id:
            raise Http404("پیش‌فاکتور مورد نظر یافت نشد.")

        master = (
            self._documents(Prefactormaster)
            .filter(gprefactormasterid__iexact=str(pre_factor_id).strip())
            .first()
        )
        if not master:
            raise Http404("پیش‌فاکتور مورد نظر یافت نشد.")

        customer = None
        if master.gcustomerid:
            customer = (
                self._customers()
                .filter(gcustomerid__iexact=str(master.gcustomerid).strip())
                .first()
            )

        details = list(
            Prefactordetail.objects.using("plus")
            .filter(
                gprefactormasterid__iexact=str(
                    master.gprefactormasterid
                ).strip()
            )
            .order_by("rowid")
        )

        kala_ids = list(
            {
                variant
                for d in details
                if d.gkalaid
                for variant in (
                    str(d.gkalaid).strip(),
                    str(d.gkalaid).strip().upper(),
                    str(d.gkalaid).strip().lower(),
                )
            }
        )
        kala_map = {}
        if kala_ids:
            kalas = Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids)
            kala_map = {
                str(k.gkalaid).strip().lower(): k
                for k in kalas
                if k.gkalaid
            }

        items = []
        total_quantity = 0
        subtotal = 0
        total_discount = 0

        for idx, d in enumerate(details, start=1):
            kala_key = str(d.gkalaid).strip().lower() if d.gkalaid else ""
            kala = kala_map.get(kala_key)
            qty = float(d.quantity or 0)
            price = float(d.unitprice or 0)
            discount = float(d.discount or 0)
            gross = qty * price
            row_total = gross - discount

            total_quantity += qty
            subtotal += gross
            total_discount += discount

            items.append(
                {
                    "row_no": idx,
                    "name": kala.kalaname
                    if kala
                    else (d.descript or "کالای نامشخص"),
                    "quantity": int(qty) if qty.is_integer() else qty,
                    "unit": kala.vahed1 if (kala and kala.vahed1) else "عدد",
                    "unit_price": int(price),
                    "discount": int(discount),
                    "row_total": int(row_total),
                }
            )

        payable = subtotal - total_discount
        pre_factor_no = master.prefactorno or "pre_factor"
        cust_name = (
            customer.custname
            if (customer and customer.custname)
            else (master.requestman or "")
        )
        filename = f"پیش‌فاکتور {cust_name} شماره {pre_factor_no}.pdf".strip()

        context = {
            "master": master,
            "customer": customer,
            "items": items,
            "total_quantity": int(total_quantity)
            if isinstance(total_quantity, float) and total_quantity.is_integer()
            else total_quantity,
            "subtotal": int(subtotal),
            "total_discount": int(total_discount),
            "payable": int(payable),
            "logo_base64": _load_logo_base64(),
            "seller_name": "رهجو پلاس",
            "seller_phone": "",
            "seller_address": "",
            "bank_card": "۶۲۱۹۸۶۱۰۹۲۳۹۹۴۲۶",
            "bank_sheba": "IR۵۲۰۵۶۰۲۱۳۷۸۰۰۰۵۳۱۱۸۰۰۰۰۱",
            "bank_owner": "خانم سپیده جیحانی",
            "bank_name": "بانک سامان",
            "pdf_filename": filename,
        }

        return render(request, "core/pre_factor_pdf.html", context)


class FactorListView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/factor_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['can_create_factor'] = not is_visitor(self.request.plus_user)
        customer_areas = _customer_areas(self._customers())
        query = self.request.GET.get("q", "").strip()
        status_filter = self.request.GET.get("status", "all").strip()

        # 1. Fetch all available SaleFactor statuses from DB (with safe fallback)
        try:
            statuses = list(
                Salefactorstatus.objects.using("plus")
                .all()
                .order_by("salefactorstatuscode")
            )
            status_map = {
                s.salefactorstatuscode: s.salefactorstatusname
                for s in statuses
            }
        except DatabaseError:
            statuses = []
            status_map = {}

        # 2. Fetch Sale Factors QuerySet
        factors_qs = (
            self._documents(Salefactormaster)
            .all()
            .order_by("-salefactordate", "-salefactorno")
        )

        if status_filter != "all" and status_filter.isdigit():
            factors_qs = factors_qs.filter(
                salefactorstatuscode=int(status_filter)
            )

        factors_list = list(factors_qs)

        # 3. Batch Fetch Customer Names, Visitor Names & Totals (No N+1)
        customer_ids = _guid_case_variants(
            sf.gcustomerid for sf in factors_list if sf.gcustomerid
        )
        customer_map = {}
        if customer_ids:
            customers = self._customers().filter(
                gcustomerid__in=customer_ids
            )
            customer_map = {
                str(c.gcustomerid).strip().lower(): c.custname
                for c in customers
                if c.gcustomerid
            }

        visitor_map = _resolve_factor_visitors(factors_list)

        sf_totals_map = {}
        sf_master_guids = _guid_case_variants(
            sf.gsalefactormasterid
            for sf in factors_list
            if getattr(sf, "gsalefactormasterid", None)
        )
        if sf_master_guids:
            try:
                sf_agg_rows = (
                    Salefactordetail.objects.using("plus")
                    .filter(gsalefactormasterid__in=sf_master_guids)
                    .values("gsalefactormasterid")
                    .annotate(
                        line_net=Sum(
                            (F("quantity") * F("unitprice"))
                            - Coalesce(F("discount"), Value(0)),
                            output_field=DecimalField(),
                        )
                    )
                )
                for row in sf_agg_rows:
                    if not isinstance(row, dict):
                        continue
                    key = str(row.get("gsalefactormasterid") or "").strip().lower()
                    if not key:
                        continue
                    sf_totals_map[key] = sf_totals_map.get(key, Decimal("0")) + Decimal(
                        str(row.get("line_net") or 0)
                    )
            except DatabaseError:
                pass

        # 4. Construct Final Data List
        factors = []
        for sf in factors_list:
            cust_key = (
                str(sf.gcustomerid).strip().lower() if sf.gcustomerid else ""
            )
            customer_name = (
                customer_map.get(cust_key)
                or sf.requestman
                or "مشتری نامشخص"
            )
            sf_key = (
                str(sf.gsalefactormasterid).strip().lower()
                if getattr(sf, "gsalefactormasterid", None)
                else ""
            )
            resolved_visitor = visitor_map.get(sf_key, "")
            visitor_name = resolved_visitor or "بدون ویزیتور"

            line_net = sf_totals_map.get(sf_key, Decimal("0"))
            master_discount = Decimal(str(getattr(sf, "discount", 0) or 0))
            total_amount = int(line_net - master_discount)

            sf_no = sf.salefactorno or ""
            if (
                query
                and query not in sf_no
                and query not in customer_name
                and query not in visitor_name
            ):
                continue

            status_name = status_map.get(sf.salefactorstatuscode, "ثبت شده")
            style = get_status_style(status_name)

            factors.append(
                {
                    "id": sf.gsalefactormasterid,
                    "branch_id": _clean_guid_str(getattr(sf, "gbranchid", None)).lower(),
                    "number": sf_no,
                    "date": sf.salefactordate or sf.createddate or "-",
                    "area_id": customer_areas.get(_clean_guid_str(sf.gcustomerid).lower(), ("", "بدون منطقه"))[0],
                    "area_name": customer_areas.get(_clean_guid_str(sf.gcustomerid).lower(), ("", "بدون منطقه"))[1],
                    "customer_name": customer_name,
                    "visitor_name": visitor_name,
                    "has_visitor": bool(resolved_visitor),
                    "total_amount": total_amount,
                    "status_code": sf.salefactorstatuscode,
                    "status_name": status_name,
                    "chip_class": style["chip_class"],
                    "dot_class": style["dot_class"],
                }
            )

        if context.get('can_create_factor'):
            from sms_notifications.models import SMSNotification
            try:
                latest = {}
                for batch in guid_batches(row['id'] for row in factors):
                    for notice in SMSNotification.objects.using('default').filter(kind='factor', factor_id__in=batch).order_by('-created_at'):
                        latest.setdefault(guid(notice.factor_id), notice)
                for row in factors:
                    notice = latest.get(guid(row['id']))
                    if notice:
                        row['sms_status_url'] = reverse('core:factor_sms_status', kwargs={'pk':row['id'], 'notificationid':notice.pk})
            except DatabaseError:
                logger.warning('SMS notification storage unavailable; run migrations.')
        context["factors"] = factors
        context["statuses"] = statuses
        context["current_status"] = status_filter
        context["query"] = query
        _document_filters(self.request, context, "factors")
        return context


class FactorDetailView(PlusLoginRequiredMixin, TemplateView):
    template_name = "core/factor_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        from_customer = (self.request.GET.get("from_customer") or "").strip()
        if from_customer:
            context["back_url"] = reverse(
                "core:customer_detail", kwargs={"pk": from_customer}
            )

        factor_id = self.kwargs.get("pk") or self.request.GET.get("id")

        if factor_id:
            master = (
                self._documents(Salefactormaster)
                .filter(gsalefactormasterid__iexact=str(factor_id).strip())
                .first()
            )
        else:
            master = (
                self._documents(Salefactormaster)
                .order_by("-salefactordate", "-salefactorno")
                .first()
            )

        if not master:
            context["factor_found"] = False
            return context

        context["factor_found"] = True
        context["master"] = master

        # 2. Fetch Status
        status_name = "ثبت شده"
        if master.salefactorstatuscode is not None:
            try:
                status_obj = (
                    Salefactorstatus.objects.using("plus")
                    .filter(salefactorstatuscode=master.salefactorstatuscode)
                    .first()
                )
                if status_obj:
                    status_name = status_obj.salefactorstatusname
            except DatabaseError:
                pass
        context["status_name"] = status_name

        # 3. Fetch Customer & Visitor Details
        customer = None
        if master.gcustomerid:
            customer = (
                self._customers()
                .filter(gcustomerid__iexact=str(master.gcustomerid).strip())
                .first()
            )
        context["customer"] = customer

        sf_key = (
            str(master.gsalefactormasterid).strip().lower()
            if getattr(master, "gsalefactormasterid", None)
            else ""
        )
        resolved_visitor = _resolve_factor_visitors([master]).get(sf_key, "")
        context["area_name"] = _customer_areas(self._customers()).get(_clean_guid_str(master.gcustomerid).lower(), ("", "بدون منطقه"))[1]
        context["visitor_name"] = resolved_visitor or "بدون ویزیتور"
        context["has_visitor"] = bool(resolved_visitor)

        # 4. Fetch Factor Line Items & Products
        details = list(
            Salefactordetail.objects.using("plus")
            .filter(
                gsalefactormasterid__iexact=str(
                    master.gsalefactormasterid
                ).strip()
            )
            .order_by("rowid")
        )

        kala_ids = list(
            {
                variant
                for d in details
                if d.gkalaid
                for variant in (
                    str(d.gkalaid).strip(),
                    str(d.gkalaid).strip().upper(),
                    str(d.gkalaid).strip().lower(),
                )
            }
        )
        kala_map = {}
        if kala_ids:
            kalas = Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids)
            kala_map = {
                str(k.gkalaid).strip().lower(): k
                for k in kalas
                if k.gkalaid
            }

        items = []
        subtotal = 0
        total_discount = float(getattr(master, "discount", 0) or 0)

        for d in details:
            kala_key = str(d.gkalaid).strip().lower() if d.gkalaid else ""
            kala = kala_map.get(kala_key)
            qty = float(d.quantity or 0)
            price = float(d.unitprice or 0)
            discount = float(d.discount or 0)
            row_total = (qty * price) - discount

            subtotal += qty * price
            total_discount += discount

            items.append(
                {
                    "name": kala.kalaname
                    if kala
                    else (d.descript or "کالای نامشخص"),
                    "code": kala.kalano if kala else "",
                    "unit": kala.vahed1
                    if (kala and kala.vahed1)
                    else (d.descript or "عدد"),
                    "quantity": int(qty) if qty.is_integer() else qty,
                    "unit_price": int(price),
                    "discount": int(discount),
                    "row_total": int(row_total),
                }
            )

        context["items"] = items
        context["subtotal"] = int(subtotal)
        context["total_discount"] = int(total_discount)
        context["total_payable"] = int(subtotal - total_discount)

        return context


class FactorPDFView(PlusLoginRequiredMixin, View):
    def get(self, request, pk=None, *args, **kwargs):
        factor_id = pk or request.GET.get("id")
        if not factor_id:
            raise Http404("فاکتور فروش مورد نظر یافت نشد.")

        master = (
            self._documents(Salefactormaster)
            .filter(gsalefactormasterid__iexact=str(factor_id).strip())
            .first()
        )
        if not master:
            raise Http404("فاکتور فروش مورد نظر یافت نشد.")

        customer = None
        if master.gcustomerid:
            customer = (
                self._customers()
                .filter(gcustomerid__iexact=str(master.gcustomerid).strip())
                .first()
            )

        details = list(
            Salefactordetail.objects.using("plus")
            .filter(
                gsalefactormasterid__iexact=str(
                    master.gsalefactormasterid
                ).strip()
            )
            .order_by("rowid")
        )

        kala_ids = list(
            {
                variant
                for d in details
                if d.gkalaid
                for variant in (
                    str(d.gkalaid).strip(),
                    str(d.gkalaid).strip().upper(),
                    str(d.gkalaid).strip().lower(),
                )
            }
        )
        kala_map = {}
        if kala_ids:
            kalas = Tblkala.objects.using("plus").filter(gkalaid__in=kala_ids)
            kala_map = {
                str(k.gkalaid).strip().lower(): k
                for k in kalas
                if k.gkalaid
            }

        items = []
        total_quantity = 0
        subtotal = 0
        total_discount = float(getattr(master, "discount", 0) or 0)

        for idx, d in enumerate(details, start=1):
            kala_key = str(d.gkalaid).strip().lower() if d.gkalaid else ""
            kala = kala_map.get(kala_key)
            qty = float(d.quantity or 0)
            price = float(d.unitprice or 0)
            discount = float(d.discount or 0)
            gross = qty * price
            row_total = gross - discount

            total_quantity += qty
            subtotal += gross
            total_discount += discount

            items.append(
                {
                    "row_no": idx,
                    "name": kala.kalaname
                    if kala
                    else (d.descript or "کالای نامشخص"),
                    "quantity": int(qty) if qty.is_integer() else qty,
                    "unit": kala.vahed1 if (kala and kala.vahed1) else "عدد",
                    "unit_price": int(price),
                    "discount": int(discount),
                    "row_total": int(row_total),
                }
            )

        payable = subtotal - total_discount
        factor_no = master.salefactorno or "factor"
        cust_name = (
            customer.custname
            if (customer and customer.custname)
            else (master.requestman or "")
        )
        filename = f"فاکتور فروش {cust_name} شماره {factor_no}.pdf".strip()

        context = {
            "master": master,
            "customer": customer,
            "items": items,
            "total_quantity": int(total_quantity)
            if isinstance(total_quantity, float) and total_quantity.is_integer()
            else total_quantity,
            "subtotal": int(subtotal),
            "total_discount": int(total_discount),
            "payable": int(payable),
            "logo_base64": _load_logo_base64(),
            "seller_name": "رهجو پلاس",
            "seller_phone": "",
            "seller_address": "",
            "bank_card": "۶۲۱۹۸۶۱۰۹۲۳۹۹۴۲۶",
            "bank_sheba": "IR۵۲۰۵۶۰۲۱۳۷۸۰۰۰۵۳۱۱۸۰۰۰۰۱",
            "bank_owner": "خانم سپیده جیحانی",
            "bank_name": "بانک سامان",
            "pdf_filename": filename,
        }

        return render(request, "core/factor_pdf.html", context)


class PaymentDuesView(PlusLoginRequiredMixin, TemplateView):
    template_name = 'core/payment_dues.html'

    def get_context_data(self, **kwargs):
        from .payment_dues import payment_schedule, factor_sections
        from .income_report import parse_date
        from django.core.paginator import Paginator
        context = super().get_context_data(**kwargs)
        today = jdatetime.date.fromgregorian(date=timezone.localdate())
        try:
            reference = parse_date(self.request.GET.get('calendar_date') or self.request.GET.get('as_of') or today.strftime('%Y/%m/%d'))
        except ValueError:
            reference = today
            context['date_error'] = 'تاریخ نامعتبر است؛ محاسبه بر اساس امروز انجام شد.'
        context.update(as_of=reference.strftime('%Y/%m/%d'), query=self.request.GET.get('q', '').strip(),
                       is_visitor_user=is_visitor(self.request.plus_user))
        context['calendar_gregorian'] = reference.togregorian().isoformat()
        def day_bound(key):
            raw = self.request.GET.get(key, '').translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789'))
            try:
                return min(100000, max(0, int(raw))) if raw else None
            except ValueError:
                return None
        minimum, maximum = day_bound('overdue_min'), day_bound('overdue_max')
        if minimum is not None and maximum is not None and minimum > maximum:
            minimum, maximum = maximum, minimum
        context.update(overdue_min=minimum, overdue_max=maximum)
        order = self.request.GET.get('order', 'debt')
        context['order'] = order if order in ('debt', 'overdue', 'age') else 'debt'
        try:
            schedule = payment_schedule(self.request.plus_user, include_filters=True, as_of=reference)
            context['due_rows'] = [r for r in factor_sections(schedule['rows']) if r['remaining'] > 0] + schedule['opening_rows']
            # Hidden role filters cannot be reintroduced through a crafted URL.
            query = self.request.GET.copy()
            query.pop('area', None)
            if context['is_visitor_user']:
                query.pop('branch', None)
                query.pop('visitor', None)
            self.request.GET = query
            _document_filters(self.request, context, 'due_rows', limit=None, include_unbranched_openings=True)
            candidates = context.pop('due_rows')
            context['customer_names'] = sorted({r['customer_name'] for r in candidates})
            from .sms_service import delivered_history
            context['sms_deliveries'] = delivered_history({r['factor_id'] for r in schedule['rows']})

            from .payment_dues import customer_search_key
            tokens = customer_search_key(context['query']).split()
            rows = [r for r in candidates if all(t in customer_search_key(r['customer_name']).replace(' ', '') for t in tokens)
                    and (minimum is None or (r['days'] is not None and r['days'] <= -minimum))
                    and (maximum is None or (r['days'] is not None and r['days'] <= 0 and r['overdue_days'] <= maximum))]
            context['payment_remaining'] = sum((r['remaining'] for r in rows), Decimal(0))
            context['due_remaining'] = sum((r['due_remaining'] for r in rows), Decimal(0))
            sort_field = {'debt': 'remaining', 'overdue': 'overdue_days', 'age': 'factor_days'}[context['order']]
            rows.sort(key=lambda r: (r[sort_field] is None, -(r[sort_field] or 0), r['factor_id']))
            params = self.request.GET.copy()
            params.pop('page', None)
            params.pop('calendar_date', None)
            params['as_of'] = context['as_of']
            context.update(pagination_query=params.urlencode(), factor_count=sum(not r.get('is_opening') for r in rows),
                           opening_count=sum(bool(r.get('is_opening')) for r in rows),
                           due_page=Paginator(rows, 20).get_page(self.request.GET.get('page')))
        except DatabaseError:
            context['payment_error'] = 'دریافت سررسیدها ممکن نشد؛ لطفاً دوباره تلاش کنید.'
        return context


# PWA delivery endpoints

@never_cache
@require_safe
def web_app_manifest(request: HttpRequest) -> HttpResponse:
    """Serve the canonical manifest at the origin root with its PWA MIME type."""
    manifest_path = settings.BASE_DIR / "static" / "manifest.json"
    return FileResponse(
        manifest_path.open("rb"),
        content_type="application/manifest+json; charset=utf-8",
    )


@never_cache
@require_safe
def service_worker(request: HttpRequest) -> HttpResponse:
    """Serve the worker at the site root so it can control every app route."""
    worker_path = settings.BASE_DIR / "static" / "serviceworker.js"
    response = FileResponse(
        worker_path.open("rb"),
        content_type="application/javascript; charset=utf-8",
    )
    response["Service-Worker-Allowed"] = "/"
    return response


# Inventory views

def inventory_unavailable(request):
    return render(request, 'core/inventory_unavailable.html', status=503)


class InventoryRoleGate:
    def dispatch(self, request, *args, **kwargs):
        if not inventory_allowed(getattr(request, 'plus_user', None)):
            raise PermissionDenied('دسترسی به عملیات انبار مجاز نیست.')
        try:
            return super().dispatch(request, *args, **kwargs)
        except DatabaseError:
            logger.exception('Inventory database operation failed')
            return inventory_unavailable(request)


class InventoryAccessMixin(PlusLoginRequiredMixin, InventoryRoleGate):
    pass


class InventoryHomeView(InventoryAccessMixin, TemplateView):
    template_name = 'core/inventory_home.html'


class InventoryOrdersView(InventoryAccessMixin, TemplateView):
    template_name = 'core/inventory_orders.html'

    def get_context_data(self, **kwargs):
        from .inventory_orders import live_orders
        from .models import Tblorderstockitems
        context = super().get_context_data(**kwargs)
        page = Paginator(live_orders().order_by('-orderstockid'), 20).get_page(self.request.GET.get('page'))
        inventories = {guid(inv.ginvid): inv.invname for inv in Tblinv.objects.using('plus').all()}
        products = {guid(p.gkalaid): p.kalaname for p in Tblkala.objects.using('plus').all()}
        rows = list(Tblorderstockitems.objects.using('plus').filter(gorderstockid__in=variants(o.gorderstockid for o in page)))
        for order in page:
            order.inventory_name = inventories.get(guid(order.ginvid), '—')
            order.lines = [dict(name=products.get(guid(row.gkalaid), 'کالای نامشخص'), quantity=row.quantityv1)
                           for row in rows if guid(row.gorderstockid) == guid(order.gorderstockid)]
        context['order_page'] = page
        return context


def receipt_context(receipt):
    rows = list(Tblreceiptstockitem.objects.using('plus').filter(
        greceiptstockid__in=variants([receipt.greceiptstockid])).order_by('receiptstockitemid'))
    products = {guid(p.gkalaid): p for p in Tblkala.objects.using('plus').filter(
        gkalaid__in=variants(row.gkalaid for row in rows))} if rows else {}
    items = []
    for row in rows:
        product = products.get(guid(row.gkalaid))
        items.append({'id': row.gkalaid, 'name': product.kalaname if product else 'کالای نامشخص',
                      'code': product.kalano if product else '', 'quantity': row.quantityv1,
                      'unit': product.vahed1 if product else ''})
    inv = Tblinv.objects.using('plus').filter(ginvid__in=variants([receipt.ginvid])).first() if receipt.ginvid else None
    branch = Branches.objects.using('plus').filter(gbranchid__in=variants([receipt.gbranchid])).first() if receipt.gbranchid else None
    status = Finalstatus.objects.using('plus').filter(code=receipt.finalstatuscode).first()
    return dict(receipt=receipt, items=items, inventory_name=inv.invname if inv else '—',
                branch_name=branch.branchname if branch else '—', status_name=status.title if status else 'نامشخص',
                can_modify=can_modify(receipt))


class ReceiptListView(InventoryAccessMixin, TemplateView):
    template_name = 'core/receipt_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            query = self.request.GET.get('q', '').strip()
            receipts = live_receipts()
            if query:
                # Receipt numbers are text, never compare GUID columns to empty strings.
                receipts = receipts.filter(receiptstockno__icontains=query.translate(str.maketrans('۰۱۲۳۴۵۶۷۸۹', '0123456789')))
            page = Paginator(receipts.order_by('-receiptstockid'), 20).get_page(self.request.GET.get('page'))
            inv_names = {guid(i.ginvid): i.invname for i in Tblinv.objects.using('plus').all()}
            branch_names = {guid(b.gbranchid): b.branchname for b in Branches.objects.using('plus').all()}
            statuses = {s.code: s.title for s in Finalstatus.objects.using('plus').all()}
            for receipt in page:
                receipt.inventory_name = inv_names.get(guid(receipt.ginvid), '—')
                receipt.branch_name = branch_names.get(guid(receipt.gbranchid), '—')
                receipt.status_name = statuses.get(receipt.finalstatuscode, 'نامشخص')
            context.update(receipt_page=page, query=query)
        except DatabaseError:
            logger.exception('Could not load inventory receipt list')
            context['inventory_error'] = 'دریافت رسیدها ممکن نشد؛ لطفاً دوباره تلاش کنید.'
        return context


class ReceiptDetailView(InventoryAccessMixin, TemplateView):
    template_name = 'core/receipt_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        receipt = get_object_or_404(live_receipts(), greceiptstockid__in=variants([self.kwargs['pk']]))
        context.update(receipt_context(receipt))
        return context


class ReceiptFormView(InventoryAccessMixin, View):
    template_name = 'core/receipt_form.html'

    def get_receipt(self, pk):
        if pk is None:
            return None
        receipt = get_object_or_404(live_receipts(), greceiptstockid__in=variants([pk]))
        if not can_modify(receipt):
            raise PermissionDenied('این رسید تأیید شده یا سند مرتبط دارد و قابل ویرایش نیست.')
        return receipt

    def form_context(self, request, receipt=None, data=None, errors=None):
        context = receipt_lookups()
        products = list(Tblkala.objects.using('plus').values('gkalaid', 'kalaname', 'kalano', 'vahed1').order_by('kalaname'))
        context['products'] = [dict(id=str(p['gkalaid']), name=p['kalaname'], code=p['kalano'] or '', unit=p['vahed1'] or '') for p in products]
        if data is not None:
            values = dict(receipt_date=data.get('receipt_date', ''), inventory=data.get('inventory', ''),
                          branch=data.get('branch', ''), description=data.get('description', ''))
            lines = [dict(id=key, quantity=qty) for key, qty in zip(data.getlist('product_id[]'), data.getlist('quantity[]'))]
        elif receipt:
            values = dict(receipt_date=receipt.receiptstockdate, inventory=receipt.ginvid,
                          branch=receipt.gbranchid, description=receipt.receiptstockdesc or '')
            lines = [dict(id=str(item.gkalaid), quantity=str(item.quantityv1)) for item in Tblreceiptstockitem.objects.using('plus').filter(
                greceiptstockid__in=variants([receipt.greceiptstockid])).order_by('receiptstockitemid')]
        else:
            values = dict(receipt_date=today_string(), inventory='', branch='', description='')
            lines = []
        # Canonical selection values avoid brace/case mismatches in the template.
        for field in ('inventory', 'branch'):
            values[field] = guid(values[field])
        for inv in context['inventories']:
            inv.option_id = guid(inv.ginvid)
        for branch in context['branches']:
            branch.option_id = guid(branch.gbranchid)
        context.update(current_user=request.plus_user, receipt=receipt, values=values,
                       initial_lines=lines, errors=errors or [], financial_year=1405)
        return context

    def get(self, request, pk=None):
        receipt = self.get_receipt(pk)
        return render(request, self.template_name, self.form_context(request, receipt))

    def post(self, request, pk=None):
        receipt = self.get_receipt(pk)
        try:
            payload = validate_payload(request.POST)
            receipt = save_receipt(payload, request.plus_user, str(pk) if pk else None)
        except ValidationError as exc:
            return render(request, self.template_name, self.form_context(request, receipt, request.POST, exc.messages), status=400)
        except Tblreceiptstock.DoesNotExist:
            raise Http404('رسید یافت نشد.')
        except DatabaseError:
            logger.exception('Could not save inventory receipt')
            return inventory_unavailable(request)
        messages.success(request, 'رسید انبار با موفقیت ذخیره شد.')
        return redirect('core:receipt_detail', pk=receipt.greceiptstockid)


class ReceiptDeleteView(InventoryAccessMixin, View):
    template_name = 'core/receipt_delete.html'

    def context(self, pk):
        receipt = get_object_or_404(live_receipts(), greceiptstockid__in=variants([pk]))
        if not can_modify(receipt):
            raise PermissionDenied('این رسید قابل حذف نیست.')
        return dict(receipt=receipt)

    def get(self, request, pk):
        return render(request, self.template_name, self.context(pk))

    def post(self, request, pk):
        context = self.context(pk)
        try:
            delete_receipt(str(pk))
        except ValidationError as exc:
            context['errors'] = exc.messages
            return render(request, self.template_name, context, status=400)
        except Tblreceiptstock.DoesNotExist:
            raise Http404('رسید یافت نشد.')
        except DatabaseError:
            logger.exception('Could not delete inventory receipt')
            context['errors'] = ['حذف رسید انجام نشد. لطفاً دوباره تلاش کنید.']
            return render(request, self.template_name, context, status=503)
        messages.success(request, 'رسید انبار و ردیف‌های آن حذف شد.')
        return redirect('core:receipt_list')


class OrderFormView(ReceiptFormView):
    template_name = 'core/order_form.html'

    def form_context(self, request, receipt=None, data=None, errors=None):
        from .inventory_orders import prefactor_choices
        context = super().form_context(request, data=data, errors=errors)
        context['prefactors'] = prefactor_choices()
        context['imported_source'] = request.session.get('inventory_order_forms', {}).get(self.form_id, {}).get('source', '')
        context['form_id'] = self.form_id
        return context

    def get(self, request):
        import uuid
        self.form_id = str(uuid.uuid4())
        forms = request.session.get('inventory_order_forms', {})
        forms[self.form_id] = {}
        request.session['inventory_order_forms'] = dict(list(forms.items())[-10:])
        return render(request, self.template_name, self.form_context(request))

    def post(self, request):
        from django.core import signing
        from .inventory_orders import prefactor_lines, save_order, line_signature
        self.form_id = request.POST.get('form_id', '')
        forms = request.session.get('inventory_order_forms', {})
        if self.form_id not in forms:
            raise PermissionDenied('فرم منقضی شده است؛ صفحه ثبت حواله را دوباره باز کنید.')
        state = forms[self.form_id]
        data = request.POST.copy()
        try:
            if data.get('action') == 'import':
                master, totals = prefactor_lines(data.get('prefactor', ''))
                state = {'source': str(master.gprefactormasterid),
                         'baseline': sorted((key, str(value.normalize())) for key, value in totals.items())}
                forms[self.form_id] = state
                request.session['inventory_order_forms'] = forms
                data.setlist('product_id[]', list(totals))
                data.setlist('quantity[]', [format(value, 'f') for value in totals.values()])
                return render(request, self.template_name, self.form_context(request, data=data))
            payload = validate_payload(data, require_branch=False, decimal_quantities=True)
            signature = line_signature(payload['lines'])
            baseline = [tuple(row) for row in state.get('baseline', [])]
            changed = bool(state.get('source')) and signature != baseline
            # Confirmation is signed over the exact submitted header and rows, not a client flag.
            confirmation = {'form': self.form_id, 'source': state.get('source'), 'lines': signature,
                            'date': payload['date'], 'inventory': guid(payload['inventory'].ginvid),
                            'description': payload['description']}
            if changed:
                try:
                    confirmed = signing.loads(data.get('confirmation', ''), salt='inventory-order', max_age=1800)
                except signing.BadSignature:
                    confirmed = None
                # JSON signing converts tuple rows to lists.
                import json
                if data.get('confirm_changes') != 'yes' or confirmed != json.loads(json.dumps(confirmation)):
                    context = self.form_context(request, data=data)
                    context['confirmation'] = signing.dumps(confirmation, salt='inventory-order')
                    return render(request, self.template_name, context, status=409)
            order = save_order(payload, request.plus_user, state.get('source'))
        except ValidationError as exc:
            return render(request, self.template_name, self.form_context(request, data=data, errors=exc.messages), status=400)
        forms.pop(self.form_id, None)
        request.session['inventory_order_forms'] = forms
        messages.success(request, f'حواله انبار شماره {order.orderstockno} با موفقیت ثبت شد.')
        return redirect('core:inventory_orders')


class InventoryBalancesView(InventoryAccessMixin, View):
    template_name = 'core/inventory_balances.html'

    def get(self, request):
        from .inventory import valid_guid, FINANCIAL_YEAR, DIGITS
        from .inventory_balances import warehouse_balances
        inventories = list(Tblinv.objects.using('plus').all().order_by('invname'))
        for inventory in inventories:
            inventory.option_id = guid(inventory.ginvid)
        raw = request.GET.get('inventory', '').strip()
        selected = valid_guid(raw)
        inventory = next((inv for inv in inventories if guid(inv.ginvid) == selected), None)
        query = request.GET.get('q', '').strip()
        sort = request.GET.get('sort', 'name')
        if sort not in ('name', 'amount_desc', 'amount_asc'):
            sort = 'name'
        context = dict(sort=sort, inventories=inventories, selected_inventory=selected, query=query,
                       financial_year=FINANCIAL_YEAR, inventory=inventory)
        if raw and not inventory:
            context['error'] = 'انبار انتخاب‌شده معتبر نیست.'
            return render(request, self.template_name, context, status=400)
        if inventory:
            from .income_report import name_key
            rows = warehouse_balances(inventory)
            if query:
                needle = name_key(query.translate(DIGITS)).lower()
                rows = [row for row in rows if needle in name_key(
                    f"{row['name']} {row['code']}".translate(DIGITS)).lower()]
            if sort != 'name':
                rows = sorted(rows, key=lambda row: (row['name'], row['code'] or ''))
                rows.sort(key=lambda row: row['amount'], reverse=sort == 'amount_desc')
            context['balance_rows'] = rows
        return render(request, self.template_name, context)


class InventoryReservedView(InventoryAccessMixin, View):
    def get(self, request):
        from .inventory import valid_guid, DIGITS
        from .income_report import name_key
        from .inventory_balances import reserved_balances
        inventories = list(Tblinv.objects.using('plus').all().order_by('invname'))
        for inventory in inventories:
            inventory.option_id = guid(inventory.ginvid)
        raw = request.GET.get('inventory', '').strip()
        selected = valid_guid(raw)
        inventory = next((inv for inv in inventories if guid(inv.ginvid) == selected), None)
        query = request.GET.get('q', '').strip()
        sort = request.GET.get('sort', 'name')
        if sort not in ('name', 'amount_desc', 'amount_asc'):
            sort = 'name'
        context = dict(inventories=inventories, selected_inventory=selected, inventory=inventory, query=query, sort=sort)
        if raw and inventory is None:
            context['error'] = 'انبار انتخاب‌شده معتبر نیست.'
            return render(request, 'core/inventory_reserved.html', context, status=400)
        if inventory:
            rows = reserved_balances(inventory)
            if query:
                needle = name_key(query.translate(DIGITS)).casefold()
                rows = [row for row in rows if needle in name_key((row['name'] or '').translate(DIGITS)).casefold()]
            if sort != 'name':
                rows.sort(key=lambda row: row['amount'], reverse=sort == 'amount_desc')
            context['reserved_rows'] = rows
        return render(request, 'core/inventory_reserved.html', context)


# CRM: reuse existing customer validation, geographic pickers and accounting helpers.
class CRMPrivateResponseMixin:
    def dispatch(self, request, *args, **kwargs):
        try:
            response = super().dispatch(request, *args, **kwargs)
        except DatabaseError:
            logger.exception('CRM database operation failed')
            if 'application/json' in request.headers.get('Accept', ''):
                response = JsonResponse({'error': 'ارتباط با پایگاه داده برقرار نشد؛ دوباره تلاش کنید.'}, status=503)
            else:
                response = render(request, 'core/crm_error.html', status=503)
        response['Cache-Control'] = 'private, no-store'
        response['Vary'] = 'Cookie'
        return response


class CRMHomeView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        if request.GET.get('tab') == 'plans':
            return redirect('core:crm_planning')
        return super().get(request, *args, **kwargs)

    template_name = 'core/crm_home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '').strip()[:100]
        tab = 'plans' if self.request.GET.get('tab') == 'plans' else 'reports'
        context.update(query=query, tab=tab)
        if tab == 'reports':
            customers = self._customers(include_prospects=True).filter(Q(deleteddate__isnull=True) | Q(deleteddate=''))
            for word in _name_key(query).split():
                customers = customers.filter(Q(custname__icontains=word) |
                    Q(custname__icontains=word.replace('ی', 'ي').replace('ک', 'ك')))
            context['customer_page'] = Paginator(customers.only('gcustomerid', 'custname', 'custtypecode',
                'mobile', 'custno', 'gareageoghrafiid').order_by('custname', 'customerid'), 24).get_page(self.request.GET.get('page'))
            from .crm_cards import decorate_customers
            context['customer_page'].object_list = decorate_customers(context['customer_page'].object_list)
        return context


class CRMCustomerAccessMixin:
    def crm_customer(self, pk):
        customers = self._customers(include_prospects=True)
        visitor = resolve_visitor(self.request.plus_user)
        if visitor and Visitplans.objects.using('plus').filter(gvisitorid__in=variants([visitor.gvisitorid]), gcustomerid__iexact=str(pk)).exists():
            customers = Tblcustomer.objects.using('plus').filter(custtypecode__in=[1, 2])
        return get_object_or_404(customers.filter(
            Q(deleteddate__isnull=True) | Q(deleteddate='')), gcustomerid__iexact=str(pk))

    def crm_salesperson(self):
        visitor = resolve_visitor(self.request.plus_user)
        if visitor is None or visitor.visitorid is None:
            raise PermissionDenied('ثبت گزارش فقط برای حساب ویزیتور فعال با شناسه یکتا مجاز است.')
        return str(visitor.gvisitorid)


class CRMCustomerView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, TemplateView):
    template_name = 'core/crm_customer.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        customer = self.crm_customer(self.kwargs['pk'])
        # History contains metadata and summaries only; audio is served on demand.
        from .crm_chat import timeline
        chat_page = timeline(customer, self.request.GET.get('page'))
        visitor = resolve_visitor(self.request.plus_user)
        source = self.request.GET.get('from_plan', '')
        try:
            source = str(uuid.UUID(source)) if source else ''
        except (ValueError, AttributeError):
            source = ''
        if source:
            plan = Visitplans.objects.using('plus').filter(gplanid__iexact=source,
                gcustomerid__in=variants([customer.gcustomerid]))
            if is_visitor(self.request.plus_user):
                plan = plan.filter(gvisitorid__in=variants([visitor.gvisitorid])) if visitor else plan.none()
            plan = plan.first()
            if plan:
                from urllib.parse import urlencode
                context['plan_back_url'] = reverse('core:crm_planning_day') + '?' + urlencode(
                    {'visitor': plan.gvisitorid, 'date': plan.plandate,
                     'period': 'month' if self.request.GET.get('period') == 'month' else 'week'})
                context['plan_period'] = 'month' if self.request.GET.get('period') == 'month' else 'week'
                context['source_plan'] = plan.gplanid
        context['crm_readonly'] = not is_visitor(self.request.plus_user)
        if not source and self.request.GET.get('from_day'):
            from .planning import parse_date, date_key
            try:
                return_day = date_key(parse_date(self.request.GET['from_day']))
                return_visitor = visitor.gvisitorid if visitor else self.request.GET.get('visitor', '')
                return_visitor = str(uuid.UUID(str(return_visitor)))
                from urllib.parse import urlencode
                context['day_return_query'] = urlencode({'from_day': return_day, 'visitor': return_visitor,
                    'period': 'month' if self.request.GET.get('period') == 'month' else 'week'})
                context['plan_back_url'] = reverse('core:crm_planning_day') + '?' + urlencode(
                    {'date': return_day, 'visitor': return_visitor, 'period': self.request.GET.get('period', 'week')})
            except (ValueError, ValidationError):
                pass
        context.update(customer=customer, report_page=chat_page,
                       can_record=is_visitor(self.request.plus_user) and visitor is not None, crm_visitor_id=str(visitor.gvisitorid) if visitor else None)
        return context


class CRMProspectCreateView(CRMPrivateResponseMixin, CustomerCreateView):
    crm_mode = 'prospect'


class CRMCustomerPromoteView(CRMPrivateResponseMixin, CustomerCreateView, CRMCustomerAccessMixin):
    crm_mode = 'promote'

    def get(self, request, pk):
        customer = self.crm_customer(pk)
        if customer.custtypecode != 1:
            return redirect('core:crm_customer', pk=customer.gcustomerid)
        link = Visitortocustomer.objects.using('plus').filter(gcustomerid__in=variants([customer.gcustomerid])).first()
        group = Customer2Group.objects.using('plus').filter(gcustomerid__in=variants([customer.gcustomerid])).first()
        context = self._build_form_context(form_values=dict(custname=customer.custname, mobile=customer.mobile or '',
            phone=customer.phone or '', address=customer.address or '', area_id=customer.gareageoghrafiid or '',
            gprovinceid=customer.gprovinceid, gcityid=customer.gcityid,
            selected_visitor_id=link.gvisitorid if link else '', selected_group_id=group.gcustomergroupid if group else ''))
        return render(request, self.template_name, context)

    def post(self, request, pk):
        self.promoting_customer = self.crm_customer(pk)
        if self.promoting_customer.custtypecode != 1:
            return redirect('core:crm_customer', pk=self.promoting_customer.gcustomerid)
        if request.POST.get('confirm_conversion') != 'yes':
            raise PermissionDenied('تأیید تبدیل مشتری الزامی است.')
        return super().post(request)


class CRMVoiceUploadView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, View):
    def post(self, request, pk):
        from .crm import validate_audio, save_audio, remove_audio
        customer = self.crm_customer(pk)
        salesperson_id = self.crm_salesperson()
        try:
            request_size = int(request.META.get('CONTENT_LENGTH') or 0)
        except ValueError:
            return JsonResponse({'error': 'اندازه درخواست معتبر نیست.'}, status=400)
        if request_size > settings.CRM_AUDIO_MAX_BYTES + 1024 * 1024:
            return JsonResponse({'error': 'حجم فایل صوتی بیش از حد مجاز است.'}, status=413)
        try:
            data = validate_audio(request.FILES.get('audio'))
        except ValidationError as exc:
            return JsonResponse({'error': exc.messages[0]}, status=400)
        from .crm_chat import stamp
        date, visit_time = stamp()
        stored_path = None
        try:
            gvisitid = str(uuid.uuid4()).upper()
            stored_path, content_type = save_audio(data, gvisitid)
            # VisitID remains a SQL Server identity, but GVisitID is now the PK.
            # Omit VisitID entirely: Django disallows a non-primary AutoField.
            values = dict(gcustomerid=customer.gcustomerid, gvisitid=gvisitid,
                gvisitorid=salesperson_id, visitdate=date, audiopath=stored_path,
                audiocontenttype=content_type, transcript=None, summary=None,
                processingstatus='pending', createdat=date, visittime=visit_time)
            connection = connections['plus']
            quote_name = connection.ops.quote_name
            columns = ', '.join(quote_name(Visitreports._meta.get_field(key).column) for key in values)
            with connection.cursor() as cursor:
                cursor.execute('INSERT INTO ' + quote_name(Visitreports._meta.db_table) +
                    ' (' + columns + ') VALUES (' + ', '.join(['%s'] * len(values)) + ')', list(values.values()))

        except (DatabaseError, OSError, ValidationError):
            if stored_path:
                remove_audio(stored_path)
            logger.error('CRM report could not be saved')
            return JsonResponse({'error': 'ذخیره گزارش انجام نشد؛ دوباره تلاش کنید.'}, status=503)
        # Recording is already durable: a planning update must never delete its audio.
        try:
            Visitplans.objects.using('plus').filter(gvisitorid__in=variants([salesperson_id]),
                gcustomerid__in=variants([customer.gcustomerid]), plandate=date).update(status='complete')
        except DatabaseError:
            logger.warning('Plan completion deferred until planning page reconciliation')
        response = JsonResponse({'visitid': str(gvisitid), 'date':date, 'time':visit_time,
            'audio_url': reverse('core:crm_report_audio', kwargs={'pk':customer.gcustomerid, 'visitid':gvisitid}),
            'transcribe_url': reverse('core:crm_transcribe', kwargs={'pk':customer.gcustomerid, 'visitid':gvisitid})}, status=201)
        response['Cache-Control'] = 'private, no-store'
        return response


class CRMTranscribeView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, View):
    def post(self, request, pk, visitid):
        from .crm import transcribe, summarize, read_audio, TranscriptionUnavailable
        customer = self.crm_customer(pk)
        salesperson_id = self.crm_salesperson()
        reports = Visitreports.objects.using('plus').filter(gcustomerid__in=variants([customer.gcustomerid]),
            gvisitid__iexact=str(visitid), gvisitorid__iexact=salesperson_id)
        report = get_object_or_404(reports)
        if report.summary:
            return JsonResponse({'summary': report.summary, 'visitid': str(visitid)})
        # An atomic compare-and-set prevents parallel provider calls for one recording.
        if not reports.filter(processingstatus__in=['pending', 'failed']).update(processingstatus='transcribing'):
            return JsonResponse({'error': 'این صدا در حال تبدیل است؛ کمی بعد صفحه را تازه کنید.'}, status=409)
        try:
            text = report.transcript
            if not text:
                data = read_audio(report.audiopath)
                text = transcribe(data)
                reports.update(transcript=text)
            reports.update(processingstatus='summarizing')
            summary = summarize(text)
            reports.update(summary=summary, processingstatus='completed')
        except (TranscriptionUnavailable, ValidationError) as exc:
            reports.update(processingstatus='failed')
            message = exc.messages[0] if isinstance(exc, ValidationError) else str(exc)
            return JsonResponse({'error': message, 'visitid': str(visitid)}, status=502)
        except Exception:
            reports.update(processingstatus='failed')
            logger.error('CRM transcription/storage failed for report %s', visitid)
            return JsonResponse({'error': 'پردازش گزارش انجام نشد؛ صدای ذخیره‌شده را دوباره پردازش کنید.'}, status=503)
        response = JsonResponse({'summary': summary, 'visitid': str(visitid)})
        response['Cache-Control'] = 'private, no-store'
        return response


class CRMReportAudioView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, View):
    def get(self, request, pk, visitid):
        from .crm import open_audio, audio_format
        customer = self.crm_customer(pk)
        report = get_object_or_404(Visitreports.objects.using('plus').only('audiopath', 'audiocontenttype'),
            gvisitid__iexact=str(visitid), gcustomerid__in=variants([customer.gcustomerid]))
        try:
            audio = open_audio(report.audiopath)
        except (OSError, ValidationError):
            raise Http404('فایل صوتی در دسترس نیست.')
        try:
            mime, ext = audio_format(audio.read(16))
            audio.seek(0)
        except ValidationError:
            audio.close()
            raise Http404('فایل صوتی معتبر نیست.')
        response = FileResponse(audio, content_type=mime, filename='visit-audio.' + ext)
        response['Cache-Control'] = 'private, no-store'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class CRMPlanningView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    """Read-only for visitors; all non-visitor users may plan active visitors."""
    def selection(self, request):
        from .planning import parse_date, today
        visitors = list(ViewAllvisitors.objects.using('plus').exclude(active=False).order_by('vizitorname'))
        visitor_user = is_visitor(request.plus_user)
        if visitor_user:
            selected = resolve_visitor(request.plus_user)
            if selected is None:
                raise PermissionDenied('شناسه یکتای ویزیتور مشخص نیست.')
        else:
            selected_id = guid(request.POST.get('visitor') or request.GET.get('visitor'))
            selected = next((v for v in visitors if guid(v.gvisitorid) == selected_id), None)
        value = request.POST.get('date') or request.GET.get('date')
        day = parse_date(value) if value else today()
        return visitors, selected, visitor_user, day

    def customers(self):
        return Tblcustomer.objects.using('plus').filter(custtypecode__in=[1, 2]).filter(
            Q(deleteddate__isnull=True) | Q(deleteddate=''))

    def day_url(self, visitor, day, period='week'):
        from urllib.parse import urlencode
        return reverse('core:crm_planning_day') + '?' + urlencode({'visitor': visitor.gvisitorid, 'date': day, 'period': period})

    def get(self, request):
        from .planning import today, date_key, reconcile
        try:
            visitors, visitor, readonly, day = self.selection(request)
        except ValidationError as exc:
            return HttpResponse(exc.messages[0], status=400)
        period = 'month' if request.GET.get('period') == 'month' else 'week'
        start = day - timedelta(days=day.weekday())  # jdatetime: Saturday == 0
        day_mode = getattr(self, 'day_page', False)
        if not day_mode and request.GET.get('day') == '1' and visitor:
            # Keep old bookmarked daily links working on the dedicated page.
            return redirect(reverse('core:crm_planning_day') + '?' + request.GET.urlencode())
        if day_mode and visitor is None:
            return redirect('core:crm_planning')
        month_start = day.replace(day=1)
        next_month = month_start.replace(year=day.year+1, month=1) if day.month == 12 else month_start.replace(month=day.month+1)
        prev_month = (month_start-timedelta(days=1)).replace(day=1)
        range_start = day if day_mode else (month_start if period == 'month' else start)
        range_end = day if day_mode else (next_month-timedelta(days=1) if period == 'month' else start+timedelta(days=5))
        plans = []
        if visitor:
            plans = list(Visitplans.objects.using('plus').filter(gvisitorid__in=variants([visitor.gvisitorid]),
                plandate__gte=date_key(range_start), plandate__lte=date_key(range_end)).order_by('planid'))
        reconcile(plans)
        week = []
        for index, name in enumerate(['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه']):
            date = date_key(start + timedelta(days=index))
            rows = [p for p in plans if p.plandate == date]
            week.append(dict(name=name, date=date, is_today=date == date_key(today()), total=len(rows), completed=sum(p.status == 'complete' for p in rows)))
        month_days = []
        cursor = month_start
        day_names = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']
        while cursor < next_month:
            date = date_key(cursor)
            rows = [p for p in plans if p.plandate == date]
            month_days.append(dict(date=date, name=day_names[cursor.weekday()], is_today=date == date_key(today()), friday=cursor.weekday() == 6,
                total=len(rows), completed=sum(p.status == 'complete' for p in rows)))
            cursor += timedelta(days=1)
        day_plans = [p for p in plans if p.plandate == date_key(day)] if day_mode else []
        customers = {}
        for batch in guid_batches([p.gcustomerid for p in day_plans]):
            customers.update({guid(c.gcustomerid): c for c in self.customers().filter(gcustomerid__in=batch)})
        from .crm_cards import decorate_customers
        decorate_customers(customers.values())
        cards = []
        for plan in day_plans:
            customer = customers.get(guid(plan.gcustomerid))
            cards.append(dict(plan=plan, customer=customer, name=customer.custname if customer else 'مشتری غیرفعال'))
        unplanned_customers = []
        if day_mode and visitor:
            planned_ids = {guid(p.gcustomerid) for p in day_plans}
            visited_ids = {guid(value) for value in Visitreports.objects.using('plus').filter(
                gvisitorid__in=variants([visitor.gvisitorid]), visitdate=date_key(day)
            ).exclude(audiopath__isnull=True).exclude(audiopath='').values_list('gcustomerid', flat=True)}
            for batch in guid_batches(visited_ids - planned_ids):
                unplanned_customers.extend(self.customers().filter(gcustomerid__in=batch))
            unplanned_customers.sort(key=lambda c: _name_key(c.custname))
        decorate_customers(unplanned_customers)
        has_plan = bool(day_plans)
        can_edit = day_mode and not readonly and day >= today() and visitor is not None
        editable = can_edit and (not has_plan or request.GET.get('edit') == '1')
        candidates = self.customers().none()
        query = request.GET.get('q', '').strip()[:100]
        if editable and query:
            candidates = self.customers()
            for word in _name_key(query).split():
                candidates = candidates.filter(Q(custname__icontains=word) | Q(custname__icontains=word.replace('ی', 'ي').replace('ک', 'ك')))
        candidate_page = Paginator(candidates.order_by('custname', 'customerid'), 30).get_page(request.GET.get('page'))
        candidate_page.object_list = decorate_customers(candidate_page.object_list)
        from urllib.parse import urlencode
        week_url = reverse('core:crm_planning') + '?' + urlencode({'visitor': visitor.gvisitorid if visitor else '', 'date': date_key(day), 'period': period})
        candidate_query = urlencode({'visitor': visitor.gvisitorid if visitor else '', 'date': date_key(day), 'q': query, 'period': period, 'edit': '1' if has_plan else '0'}) + '&'
        view_url = self.day_url(visitor, date_key(day), period) if visitor else reverse('core:crm_planning')
        day_name = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه'][day.weekday()]
        from .planning_areas import visitor_areas
        from .crm_chat import day_notes
        return render(request, 'core/crm_planning_day.html' if day_mode else 'core/crm_planning.html', dict(visitors=visitors, visitor=visitor, readonly=readonly,
            date=date_key(day), day_name=day_name, week_url=week_url, candidate_query=candidate_query,
            period=period, month_days=month_days, month_title=day.strftime('%Y/%m'),
            previous_date=date_key(prev_month if period == 'month' else start-timedelta(days=7)),
            next_date=date_key(next_month if period == 'month' else start+timedelta(days=7)),
            is_past=day < today(), is_friday=day.weekday() == 6,
            week=week, day_mode=day_mode, cards=cards, editable=editable,
            day_notes=day_notes(visitor, date_key(day)) if day_mode else [],
            unplanned_customers=unplanned_customers, has_plan=has_plan, can_edit=can_edit, view_url=view_url, edit_url=view_url+'&edit=1',
            min_replan_gregorian=max(today(), day+timedelta(days=1)).togregorian().isoformat(),
            prev_week=date_key(start-timedelta(days=7)), next_week=date_key(start+timedelta(days=7)),
            areas=visitor_areas(visitor) if editable else [],
            candidates=candidate_page, query=query, calendar_gregorian=timezone.localdate().isoformat()))

    def post(self, request):
        from .planning import today, date_key, parse_date, insert_plan, reconcile
        if is_visitor(request.plus_user):
            raise PermissionDenied('ویرایش برنامه برای ویزیتور مجاز نیست.')
        try:
            visitors, visitor, readonly, day = self.selection(request)
            if visitor is None:
                raise ValidationError('ابتدا ویزیتور را انتخاب کنید.')
            creator = guid(getattr(request.plus_user, 'gucode', None))
            if not creator:
                raise PermissionDenied('شناسه کاربر معتبر نیست.')
            with transaction.atomic(using='plus'):
                # Serialize all edits for a visitor to prevent duplicate day/customer rows.
                get_object_or_404(ViewAllvisitors.objects.using('plus').select_for_update(), gvisitorid=visitor.gvisitorid)
                existing = list(Visitplans.objects.using('plus').filter(gvisitorid__in=variants([visitor.gvisitorid]), plandate=date_key(day)))
                reconcile(existing)
                if request.POST.get('action') == 'replan':
                    source = next((p for p in existing if guid(p.gplanid) == guid(request.POST.get('plan'))), None)
                    customer_id = source.gcustomerid if source else request.POST.get('customer', '')
                    if source is None and (request.POST.get('plan') or not customer_id or not Visitreports.objects.using('plus').filter(
                        gvisitorid__in=variants([visitor.gvisitorid]), visitdate=date_key(day),
                        gcustomerid__in=variants([customer_id])).exclude(audiopath__isnull=True).exclude(audiopath='').exists()):
                        raise ValidationError('برنامه یا بازدید خارج از برنامه مورد نظر یافت نشد.')
                    target = parse_date(request.POST.get('target'))
                    if target <= day or target < today():
                        raise ValidationError('تاریخ جدید باید پس از بازدید قبلی، از امروز به بعد باشد.')
                    if not self.customers().filter(gcustomerid__in=variants([customer_id])).exists():
                        raise ValidationError('مشتری فعال نیست.')
                    if not Visitplans.objects.using('plus').filter(gvisitorid__in=variants([visitor.gvisitorid]),
                        gcustomerid__in=variants([customer_id]), plandate=date_key(target)).exists():
                        insert_plan(visitor.gvisitorid, customer_id, creator, date_key(target))
                    day = target
                else:
                    if day < today():
                        raise ValidationError('ویرایش برنامه گذشته مجاز نیست.')
                    action = request.POST.get('action', 'create')
                    if action not in ('create', 'update'):
                        raise ValidationError('عملیات برنامه معتبر نیست.')
                    if existing and action != 'update':
                        return HttpResponse('برنامه قبلاً ثبت شده است؛ از ویرایش برنامه استفاده کنید.', status=409)
                    if not existing and action == 'update':
                        return HttpResponse('برنامه تغییر کرده است؛ صفحه را تازه کنید.', status=409)
                    # The posted final set is authoritative. Area expansion happens in the draft UI.
                    submitted = request.POST.getlist('customers')
                    if 'customers_json' in request.POST:
                        try:
                            submitted = json.loads(request.POST['customers_json'])
                        except (ValueError, TypeError):
                            raise ValidationError('فهرست مشتریان معتبر نیست.')
                        if not isinstance(submitted, list) or any(not isinstance(value, str) for value in submitted):
                            raise ValidationError('فهرست مشتریان معتبر نیست.')
                    ids = {guid(value) for value in submitted}
                    if not ids or None in ids or '' in ids or len(ids) > 5000:
                        raise ValidationError('حداقل یک مشتری و حداکثر ۵۰۰۰ مشتری انتخاب کنید.')
                    chosen = {}
                    for batch in guid_batches(ids):
                        chosen.update({guid(c.gcustomerid): c.gcustomerid for c in self.customers().filter(gcustomerid__in=batch)})
                    if set(chosen) != ids:
                        raise ValidationError('یک یا چند مشتری نامعتبر یا غیرفعال است.')
                    old = {guid(p.gcustomerid) for p in existing}
                    for p in existing:
                        if guid(p.gcustomerid) not in ids and p.status != 'complete':
                            Visitplans.objects.using('plus').filter(gplanid=p.gplanid).delete()
                    for key in ids - old:
                        insert_plan(visitor.gvisitorid, chosen[key], creator, date_key(day))
            messages.success(request, 'برنامه ذخیره شد.')
            url = self.day_url(visitor, date_key(day), 'month' if request.POST.get('period') == 'month' else 'week') + '&saved=1'
            if request.POST.get('action') == 'replan' and 'application/json' in request.headers.get('Accept', ''):
                return JsonResponse({'ok': True, 'url': url})
            return redirect(url)
        except ValidationError as exc:
            if request.POST.get('action') == 'replan':
                if 'application/json' in request.headers.get('Accept', ''):
                    return JsonResponse({'error': exc.messages[0]}, status=400)
                messages.error(request, exc.messages[0])
                from urllib.parse import urlencode
                return redirect(reverse('core:crm_planning_day') + '?' + urlencode({
                    'visitor': request.POST.get('visitor', ''), 'date': request.POST.get('date', ''),
                    'period': 'month' if request.POST.get('period') == 'month' else 'week'}))
            return HttpResponse(exc.messages[0], status=400)


class CRMPlanningDayView(CRMPlanningView):
    day_page = True


class CRMPlanningAreaView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def get(self, request):
        if is_visitor(request.plus_user):
            raise PermissionDenied()
        from .planning_areas import visitor_customers, visitor_areas
        try:
            visitor_id = str(uuid.UUID(request.GET.get('visitor', '')))
            area_ids = {str(uuid.UUID(value)).lower() for value in request.GET.getlist('area')}
        except (ValueError, TypeError, AttributeError):
            return JsonResponse({'error': 'ویزیتور یا منطقه معتبر نیست.'}, status=400)
        if not area_ids or len(area_ids) > 500:
            return JsonResponse({'error': 'بین ۱ تا ۵۰۰ منطقه انتخاب کنید.'}, status=400)
        visitor = get_object_or_404(ViewAllvisitors.objects.using('plus').exclude(active=False), gvisitorid__iexact=visitor_id)
        allowed = {guid(value) for value in visitor_areas(visitor).values_list('gareageographyid', flat=True)}
        if not area_ids.issubset(allowed):
            return JsonResponse({'error': 'منطقه انتخاب‌شده متعلق به مشتریان این ویزیتور نیست.'}, status=400)
        from django.db.models.functions import Lower
        customers = visitor_customers(visitor).annotate(area_key=Lower('gareageoghrafiid')).filter(area_key__in=area_ids).order_by('custname')
        from .crm_cards import decorate_customers
        rows = list(customers[:5001])
        if len(rows) > 5000:
            return JsonResponse({'error': 'این منطقه بیش از ۵۰۰۰ مشتری دارد؛ منطقه کوچک‌تری انتخاب کنید.'}, status=400)
        decorate_customers(rows)
        return JsonResponse({'customers': [dict(gcustomerid=c.gcustomerid, custname=c.custname,
            mobile=c.mobile or '', area=c.crm_area, last_visit=c.crm_last_visit, potential=c.custtypecode == 1) for c in rows]})


class CRMProspectEditView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def prospect(self, request, pk):
        if is_visitor(request.plus_user):
            raise PermissionDenied('ویرایش مشتری بالقوه برای ویزیتور مجاز نیست.')
        return get_object_or_404(Tblcustomer.objects.using('plus').filter(
            Q(deleteddate__isnull=True) | Q(deleteddate='')),
            gcustomerid__iexact=str(pk), custtypecode=1)

    def display(self, request, customer, values=None, errors=None):
        if values is None:
            values = {field: getattr(customer, field, '') or '' for field in ('custname', 'mobile', 'phone', 'address')}
            values['area'] = guid(customer.gareageoghrafiid)
        return render(request, 'core/crm_prospect_edit.html', dict(customer=customer, values=values,
            errors=errors or [], areas=Areageography.objects.using('plus').order_by('name')))

    def get(self, request, pk):
        return self.display(request, self.prospect(request, pk))

    def post(self, request, pk):
        customer = self.prospect(request, pk)
        values = {field: request.POST.get(field, '').strip() for field in ('custname', 'mobile', 'phone', 'address', 'area')}
        errors = []
        for field in ('custname', 'mobile', 'phone', 'address'):
            maximum = Tblcustomer._meta.get_field(field).max_length
            if maximum and len(values[field]) > maximum:
                errors.append('طول اطلاعات واردشده بیش از حد مجاز است.')
        if not values['custname']:
            errors.append('نام مشتری الزامی است.')
        area = None
        if values['area']:
            area = Areageography.objects.using('plus').filter(gareageographyid__iexact=values['area']).first()
            if area is None:
                errors.append('منطقه انتخاب‌شده معتبر نیست.')
        if errors:
            return self.display(request, customer, values, errors)
        with transaction.atomic(using='plus'):
            customer = get_object_or_404(Tblcustomer.objects.using('plus').select_for_update().filter(
                Q(deleteddate__isnull=True) | Q(deleteddate='')), gcustomerid__iexact=str(pk), custtypecode=1)
            for field in ('custname', 'mobile', 'phone', 'address'):
                setattr(customer, field, values[field])
            customer.gareageoghrafiid = area.gareageographyid if area else None
            customer.lastupdatedby = str(request.plus_user.uname or '')[:100]
            customer.lastupdateddate = jdatetime.date.fromgregorian(date=timezone.localdate()).strftime('%Y/%m/%d')
            customer.save(using='plus', update_fields=['custname', 'mobile', 'phone', 'address',
                'gareageoghrafiid', 'lastupdatedby', 'lastupdateddate'])
        return redirect('core:crm_customer', pk=customer.gcustomerid)


class CRMDayNoteView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, View):
    def post(self, request):
        from .crm_chat import manager_id, stamp, insert_counter
        from .planning import parse_date, date_key
        creator = manager_id(request)
        try:
            date = date_key(parse_date(request.POST.get('date')))
        except ValidationError as exc:
            return HttpResponse(exc.messages[0], status=400)
        visitor = get_object_or_404(ViewAllvisitors.objects.using('plus'),
            gvisitorid__iexact=request.POST.get('visitor', ''))
        action = request.POST.get('action', 'create')
        note = request.POST.get('note', '').strip()
        if action not in ('create', 'edit', 'delete'):
            return HttpResponse('عملیات نامعتبر است.', status=400)
        if action != 'delete' and (not note or len(note) > 500):
            return HttpResponse('یادداشت باید بین ۱ تا ۵۰۰ نویسه باشد.', status=400)
        if action == 'create':
            insert_counter(Visitnotes, 'noteid', dict(gnoteid=str(uuid.uuid4()).upper(), gcreatorid=creator,
                gvisitorid=visitor.gvisitorid, note=note, notedate=date, notetime=stamp()[1]))
        else:
            with transaction.atomic(using='plus'):
                existing = get_object_or_404(Visitnotes.objects.using('plus').select_for_update(),
                    gnoteid__iexact=request.POST.get('note_id', ''), notedate=date,
                    gvisitorid__in=variants([visitor.gvisitorid]))
                if action == 'delete':
                    existing.delete(using='plus')
                else:
                    existing.note = note
                    existing.save(using='plus', update_fields=['note'])
        from urllib.parse import urlencode
        return redirect(reverse('core:crm_planning_day') + '?' + urlencode(dict(date=date,
            visitor=visitor.gvisitorid, period=request.POST.get('period','week'))))



class CRMSummaryEditView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, View):
    def post(self, request, pk, visitid):
        from .crm_chat import manager_id
        manager_id(request)
        customer = self.crm_customer(pk)
        summary = request.POST.get('summary','').strip()
        if not summary or len(summary) > 1000:
            return HttpResponse('خلاصه باید بین ۱ تا ۱۰۰۰ نویسه باشد.', status=400)
        with transaction.atomic(using='plus'):
            report = get_object_or_404(Visitreports.objects.using('plus').select_for_update(),
                gvisitid__iexact=str(visitid), gcustomerid__in=variants([customer.gcustomerid]))
            if report.processingstatus in ('transcribing','summarizing'):
                return HttpResponse('پردازش گزارش هنوز در حال اجرا است.', status=409)
            report.summary = summary
            report.processingstatus = 'completed'
            report.save(using='plus', update_fields=['summary','processingstatus'])
        return redirect('core:crm_customer', pk=customer.gcustomerid)


class CRMMessageCreateView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, View):
    def post(self, request, pk):
        from .crm_chat import manager_id, stamp, insert_counter
        from .crm import validate_audio, save_audio, remove_audio
        sender = manager_id(request)
        customer = self.crm_customer(pk)
        try:
            size = int(request.META.get('CONTENT_LENGTH') or 0)
        except ValueError:
            return JsonResponse({'error':'اندازه درخواست معتبر نیست.'}, status=400)
        if size > settings.CRM_AUDIO_MAX_BYTES + 1024*1024:
            return JsonResponse({'error':'حجم پیام بیش از حد مجاز است.'}, status=413)
        text = request.POST.get('text','').strip()
        audio = request.FILES.get('audio')
        if bool(text) == bool(audio) or len(text) > 1000:
            return JsonResponse({'error':'یک پیام متنی (حداکثر ۱۰۰۰ نویسه) یا صوتی ارسال کنید.'}, status=400)
        key = str(uuid.uuid4()).upper()
        date, time = stamp()
        path, mime = None, None
        try:
            if audio:
                path, mime = save_audio(validate_audio(audio), key)
            insert_counter(Visitmessages, 'messageid', dict(gmessageid=key, gsenderid=sender,
                gcustomerid=customer.gcustomerid, messagetype='AUDIO' if audio else 'TEXT',
                messagetext=text or None, audiopath=path, audiocontenttype=mime, createdat=date, messagetime=time))
        except ValidationError as exc:
            return JsonResponse({'error':exc.messages[0]}, status=400)
        except (OSError, DatabaseError):
            if path:
                remove_audio(path)
            return JsonResponse({'error':'ذخیره پیام انجام نشد.'}, status=503)
        return JsonResponse({'ok':True}, status=201)


class CRMMessageAudioView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, View):
    def get(self, request, pk, messageid):
        from .crm import open_audio, audio_format
        customer = self.crm_customer(pk)
        message = get_object_or_404(Visitmessages.objects.using('plus'), gmessageid__iexact=str(messageid),
            gcustomerid__in=variants([customer.gcustomerid]), messagetype='AUDIO')
        try:
            audio = open_audio(message.audiopath)
        except (OSError, ValidationError):
            raise Http404()
        try:
            mime, extension = audio_format(audio.read(16)); audio.seek(0)
        except ValidationError:
            audio.close(); raise Http404()
        response = FileResponse(audio, content_type=mime, filename='message.'+extension)
        response['Cache-Control'] = 'private, no-store'
        response['X-Content-Type-Options'] = 'nosniff'
        return response


class CRMMessageManageView(CRMPrivateResponseMixin, PlusLoginRequiredMixin, CRMCustomerAccessMixin, View):
    def post(self, request, pk, messageid):
        from .crm_chat import manager_id
        from .crm import remove_audio
        manager_id(request)
        customer = self.crm_customer(pk)
        action = request.POST.get('action')
        if action not in ('edit', 'delete'):
            return JsonResponse({'error': 'عملیات نامعتبر است.'}, status=400)
        with transaction.atomic(using='plus'):
            message = get_object_or_404(Visitmessages.objects.using('plus').select_for_update(),
                gmessageid__iexact=str(messageid), gcustomerid__in=variants([customer.gcustomerid]))
            if action == 'edit':
                text = request.POST.get('text', '').strip()
                if message.messagetype != 'TEXT' or not text or len(text) > 1000:
                    return JsonResponse({'error': 'فقط متن بین ۱ تا ۱۰۰۰ نویسه قابل ویرایش است.'}, status=400)
                message.messagetext = text
                message.save(using='plus', update_fields=['messagetext'])
            else:
                path = message.audiopath if message.messagetype == 'AUDIO' else None
                message.delete(using='plus')
                if path:
                    transaction.on_commit(lambda: remove_audio(path), using='plus', robust=True)
        return JsonResponse({'ok': True})
