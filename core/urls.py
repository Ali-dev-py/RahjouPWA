from django.urls import path, register_converter
from .converters import InventoryUUIDConverter

from .views import *
from .sale_conversion import SaleRequestConvertView
from .prefactor_actions import PreFactorActionView
from .factor_creation import FactorCreateView
from .factor_sms import FactorSMSView, FactorSMSStatusView

register_converter(InventoryUUIDConverter, "inventory_uuid")

app_name = "core"

urlpatterns = [
    path("factors/<inventory_uuid:pk>/sms/<int:notificationid>/", FactorSMSStatusView.as_view(), name="factor_sms_status"),
    path("factors/<inventory_uuid:pk>/sms/", FactorSMSView.as_view(), name="factor_sms"),
    path("factors/new/", FactorCreateView.as_view(), name="factor_create"),
    path("pre-factors/<inventory_uuid:pk>/action/", PreFactorActionView.as_view(), name="pre_factor_action"),
    path("crm/customers/<inventory_uuid:pk>/messages/<inventory_uuid:messageid>/manage/", CRMMessageManageView.as_view(), name="crm_message_manage"),
    path("sale-requests/<inventory_uuid:pk>/convert/", SaleRequestConvertView.as_view(), name="sale_request_convert"),
    path("crm/planning/notes/", CRMDayNoteView.as_view(), name="crm_day_note"),
    path("crm/customers/<inventory_uuid:pk>/messages/", CRMMessageCreateView.as_view(), name="crm_message_create"),
    path("crm/customers/<inventory_uuid:pk>/messages/<inventory_uuid:messageid>/audio/", CRMMessageAudioView.as_view(), name="crm_message_audio"),
    path("crm/customers/<inventory_uuid:pk>/reports/<inventory_uuid:visitid>/edit/", CRMSummaryEditView.as_view(), name="crm_summary_edit"),
    path("crm/planning/", CRMPlanningView.as_view(), name="crm_planning"),
    path("crm/planning/day/", CRMPlanningDayView.as_view(), name="crm_planning_day"),
    path("crm/planning/area/", CRMPlanningAreaView.as_view(), name="crm_planning_area"),
    path("crm/", CRMHomeView.as_view(), name="crm_home"),
    path("crm/prospects/<inventory_uuid:pk>/edit/", CRMProspectEditView.as_view(), name="crm_prospect_edit"),
    path("crm/prospects/new/", CRMProspectCreateView.as_view(), name="crm_prospect_create"),
    path("crm/customers/<inventory_uuid:pk>/", CRMCustomerView.as_view(), name="crm_customer"),
    path("crm/customers/<inventory_uuid:pk>/promote/", CRMCustomerPromoteView.as_view(), name="crm_promote"),
    path("crm/customers/<inventory_uuid:pk>/voice/", CRMVoiceUploadView.as_view(), name="crm_voice_upload"),
    path("crm/customers/<inventory_uuid:pk>/reports/<inventory_uuid:visitid>/transcribe/", CRMTranscribeView.as_view(), name="crm_transcribe"),
    path("crm/customers/<inventory_uuid:pk>/reports/<inventory_uuid:visitid>/audio/", CRMReportAudioView.as_view(), name="crm_report_audio"),
    path("sales/", SalesHomeView.as_view(), name="sales_home"),
    path("inventory/reserved/", InventoryReservedView.as_view(), name="inventory_reserved"),
    path("inventory/balances/", InventoryBalancesView.as_view(), name="inventory_balances"),
    path("inventory/", InventoryHomeView.as_view(), name="inventory_home"),
    path("inventory/orders/new/", OrderFormView.as_view(), name="order_create"),
    path("inventory/orders/", InventoryOrdersView.as_view(), name="inventory_orders"),
    path("inventory/receipts/", ReceiptListView.as_view(), name="receipt_list"),
    path("inventory/receipts/new/", ReceiptFormView.as_view(), name="receipt_create"),
    path("inventory/receipts/<inventory_uuid:pk>/", ReceiptDetailView.as_view(), name="receipt_detail"),
    path("inventory/receipts/<inventory_uuid:pk>/edit/", ReceiptFormView.as_view(), name="receipt_edit"),
    path("inventory/receipts/<inventory_uuid:pk>/delete/", ReceiptDeleteView.as_view(), name="receipt_delete"),
    path("", SplashView.as_view(), name="splash"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("payment-dues/", PaymentDuesView.as_view(), name="payment_dues"),
    path("dashboard/dues-summary/", DashboardDuesSummaryView.as_view(), name="dashboard_dues_summary"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("income-report/pdf/", IncomeReportPDFView.as_view(), name="income_report_pdf"),
    path("income-report/", IncomeReportView.as_view(), name="income_report"),
    path("customers/", CustomersView.as_view(), name="customers"),
    path("customers/create/", CustomerCreateView.as_view(), name="customer_create"),
    path("customers/<str:pk>/edit/", CustomerEditView.as_view(), name="customer_edit"),
    path("customers/<str:pk>/", CustomerDetailView.as_view(), name="customer_detail"),
    path("sale-requests/", SaleRequestListView.as_view(), name="sale_request_list"),
    path("sale-requests/detail/", SaleRequestDetailView.as_view(), name="sale_request_detail"),
    path("sale-requests/detail/<str:pk>/", SaleRequestDetailView.as_view(), name="sale_request_detail"),
    path("sale-requests/<str:pk>/edit/", SaleRequestEditView.as_view(), name="sale_request_edit"),
    path("sale-requests/<str:pk>/delete/", SaleRequestDeleteView.as_view(), name="sale_request_delete"),
    path("sale-requests/<str:pk>/shortages/", SaleRequestShortagesView.as_view(), name="sale_request_shortages"),
    path("sale-requests/<str:pk>/pdf/", SaleRequestPDFView.as_view(), name="sale_request_pdf"),
    path("sale-requests/new/", SaleRequestCreateView.as_view(), name="sale_request_create"),
    path("pre-factors/", PreFactorListView.as_view(), name="pre_factor_list"),
    path("pre-factors/detail/", PreFactorDetailView.as_view(), name="pre_factor_detail"),
    path("pre-factors/detail/<str:pk>/", PreFactorDetailView.as_view(), name="pre_factor_detail"),
    path("pre-factors/<str:pk>/pdf/", PreFactorPDFView.as_view(), name="pre_factor_pdf"),
    path("factors/", FactorListView.as_view(), name="factor_list"),
    path("factors/detail/", FactorDetailView.as_view(), name="factor_detail"),
    path("factors/detail/<str:pk>/", FactorDetailView.as_view(), name="factor_detail"),
    path("factors/<str:pk>/pdf/", FactorPDFView.as_view(), name="factor_pdf"),
    path("offline/", OfflineView.as_view(), name="offline"),
]
