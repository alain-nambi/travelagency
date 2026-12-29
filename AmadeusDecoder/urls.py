from django.urls import path, include
from . import views

from .views import home
from .views.Dashboard import dashboard
from .views.Manage_customers import *
from .views.Manage_users import users, register, user_details
from .views.Account import account
from .views.Tools import *
from .views.Setting import setting
from .views.Login import *
from .views.Home import *
from .views.Comment import *
from .views.Home_copy import home_copy
from .views.Ticket_import import *


urlpatterns = [
    path('', index, name = "index"),
    path('loginPage/', loginPage, name = "loginPage"),
    path('logout/', logoutUser, name = "logout"),
    path('home/', home, name = "home"),
    path('home/pnr/<int:pnr_id>/', pnr_details, name = 'pnr_details'),
    path('dashboard/', dashboard, name = "dashboard"),
    path('customers/', customers, name = "customers"),
    path('users/', users, name = "users"),
    path('users/<int:user_id>/', user_details, name = "user_details"),
    path('register/', register, name = "register"),
    path('tools/', tools, name = "tools"),
    path('setting/', setting, name = "setting"),
    path('account/', account, name = "account"),
    path('comment/', comment, name = 'comment'),
    path('comment-list/', comment_list, name = 'comment-list'),
    path('pnr-missing/',pnr_missing_list,name = 'pnr_missing_list'),
    path('comment-detail/<int:comment_id>', comment_detail, name = 'comment-detail'),
    path('comment-list/update-comment-state/', update_comment_state, name = "update-comment-state"),
    path('comment-detail/update-comment-state/', update_comment_state, name = "update-comment-state"),
    path('home/get-pnr-user-copying/', get_pnr_user_copying, name='get-pnr-user-copying'),
    path('home/pnr/create-customer/', create_customer, name = 'create_customer'),
    path('home/pnr/<int:pnr_id>/get-order/', get_order, name='get-order'),
    path('home/pnr_research', pnr_research, name = 'pnr_research'), 
    path('home/pnr_search_by_pnr_number', pnr_search_by_pnr_number, name = 'pnr_search_by_pnr_number'),
    path('home/reduce-fee-request', reduce_fee, name = 'reduce_fee_request'),
    path('home/fee-request-accepted/<int:request_id>/<str:amount>/<str:choice_type>/<str:token>', reduce_fee_request_accepted, name='reduce_fee_request_accepted'),
    path('home/fee-request-rejected/<int:request_id>/<str:choice_type>/<str:token>', reduce_fee_request_rejected, name='reduce_fee_request_rejected'),
    path('home/fee-request-modify/<int:request_id>/<str:choice_type>/<str:token>', reduce_fee_request_modify, name='reduce_fee_request_modify'),
    path('home/pnr/<int:pnr_id>/get-quotation/', get_quotation, name='get-quotation'),
    path('home/pnr/modify-customer/', modify_customer_info, name = 'modify_customer'),
    path('home/pnr/modify-customer-in-passenger-invoice/', modify_customer_in_passenger_invoice, name = 'modify_customer_in_passenger_invoice'),
    path('home/pnr/<int:pnr_id>/get-product/', get_product, name= 'get_product'),
    path('home/get-not-fetched-pnr/', get_pnr_not_fetched, name= 'get_pnr_not_fetched'),
    path('home/pnr/<int:pnr_id>/save_pnr_detail_modification/', save_pnr_detail_modification, name='save_pnr_detail_modification'),
    path('home/pnr/<int:pnr_id>/import_product/', import_product, name='import_product'),
    path('home/pnr/<int:pnr_id>/delete-customer/', delete_customer, name='delete_customer'),
    path('home/pnr/<int:pnr_id>/find-customer/', find_customer, name='find_customer'),
    path('home/customer/import_customer/', call_customer_import, name='import_customer'),
    path('home/product/import_product_odoo/', call_product_import, name='import_product_odoo'),
    path('home/search-customer/', search_client_by_intitule, name= 'search_client_by_intitule'),
    path('home/get-all-coutries/', get_all_countries, name= 'get_all_countries'),
    path('home/get-all-departments/', get_all_departments, name= 'get_all_departments'),
    path('home/get-all-municipalities/', get_all_municipalities, name= 'get_all_municipalities'),
    path('home/other-fee/remove/', remove_other_fee_service, name='remove_other_fee_service'),
    path('home/get-all-products/', get_all_products, name='get_all_products'),
    path('home/get-invoice-number-to-uncommand/<str:numeroPnr>', get_invoice_number, name='get_invoice_number'),
    path('home/unorder-pnr',unorder_pnr, name='unorder_pnr'),
    path('home/get-all-pnr-unordered',get_all_pnr_unordered, name='get_all_pnr_unordered'),
    path('home/unordered-pnr-research', unordered_pnr_research, name= 'unordered_pnr_research'),
    path('home/verif/ticket', verif_ticket, name= 'verif_ticket'),
    path('home/save-ticket-anomalie', save_ticket_anomalie, name= 'save_ticket_anomalie'),
    path('home/get-all-anomalies', get_all_anomalies, name='get_all_anomalies'),
    path('home/update-ticket', update_ticket, name='update_ticket'),
    path('home/get-passengers-and-segments', getPassengersAndSegmets, name= 'getPassengersAndSegmets'),
    path('home/get-passenger-and-segment-By-Id', getPassengerAndSegmentById, name='getPassengerAndSegmentById'),
    path('home/anomaly-details/<int:pnr_id>', anomaly_details, name='anomaly_details'),
    path('home/liste-commandes', liste_commandes, name='liste_commandes'),
    path('home/refuse-anomaly', refuse_anomaly, name='refuse_anomaly'),
    path('home/drop-anomaly',drop_anomaly, name='drop_anomaly'),
    path('home/update-anomaly', updateAnomaly, name='update_anomaly'),
    path('home/ticket-delete',ticket_delete,name='ticket_delete'),
    path('comment/get-unshowed-tickets',get_unshowed_tickets, name='get_unshowed_tickets'),
    path('check-uninvoiced-status/', uncheck_ticket_in_passenger_invoiced, name='uncheck_ticket_in_passenger_invoiced'),
    path('home/get-service-supplier-list',get_service_supplier_list,name='get_service_supplier_list'),
    path('home/save-hotel',save_hotel,name='save_hotel'),
    path('home/save-taxi',save_taxi,name='save_taxi'),
    path('home/add-service-supplier',add_service_supplier, name='add_service_supplier'),
    path('home/unorder-pnr/add-motif', addMotif,name="add_motif"),
    path('home/pnr/cancel/<int:pnr_id>',cancel_pnr,name="cancel_pnr"),
    path('customer/details/<int:customer_id>',customer_details,name="customer_details"),
    path('customer/updateInfo',modify_customer,name='modify_customer'),
    path('customer-search/',search_customers,name='search_customers'),
    path('home/get-all-pnr-not-fetched',get_all_pnr_not_fetched, name='get_all_pnr_not_fetched'),
    path('ajax/updated-pnrs/', get_updated_pnrs, name='get_updated_pnrs'),
    path('not-fetched-list/update-state/', update_not_fetched_state, name = "update-not-fetched-state"),
    path('not-fetched-list/my-history/', views.get_my_pnr_history, name='get_my_pnr_history'),
    path("tickets/import/ajax/", import_tickets_ajax, name="import_tickets_ajax"),
]
