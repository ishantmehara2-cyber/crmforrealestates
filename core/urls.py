from django.contrib import admin
from django.urls import path
from . import views

app_name = "core"
urlpatterns = [       
    path('login/', views.login_user, name='login'),
    path('forgot-password/', views.password_reset_view, name='password_reset'),
    path('logout/', views.logout_view, name='logout_view'),
    path('switch-tenant/<int:company_id>/', views.switch_tenant, name='switch_tenant'),
    path('', views.home, name='home'),
    path(
        "success/<str:strpath>",
        views.success,
        name="success",
    ),
    path(
        "success/<str:strpath>/<int:arg1>",
        views.success,
        name="success",
    ),
    path(
        "success/<str:strpath>/<int:arg1>/<int:arg2>",
        views.success,
        name="success",
    ),
    path(
        "success/<str:strpath>/<int:arg1>/<int:arg2>/<int:arg3>",
        views.success,
        name="success",
    ),
    path(
        "success/<str:strpath>/<int:arg1>/<int:arg2>/<int:arg3>/<int:arg4>",
        views.success,
        name="success",
    ),
    path(
        "success/<str:strpath>/<int:arg1>/<int:arg2>/<int:arg3>/<int:arg4>/<int:arg5>",
        views.success,
        name="success",
    ),
    
    # Topic
    path("topic", views.topic, name="topic"),
    path("topic-add", views.topic_add, name="topic-add"),
    path("topic-edit/<int:TopicId>", views.topic_edit, name="topic-edit"),
    # datasource
    path('get-available-properties/', views.get_available_properties, name='get_available_properties'),
    path('get-property-details/', views.get_property_details, name='get_property_details'),
    path('get-all-properties/', views.get_all_properties, name='get_all_properties'),  # Add this line
    path("datasource", views.datasource, name="datasource"),
    path("datasource-add", views.datasource_add, name="datasource-add"),
    path("datasource-edit/<int:Id>", views.datasource_edit, name="datasource-edit"),
   path('get-company-properties/', views.get_company_properties, name='get_company_properties'),
      path('ajax/get-properties-by-company/', views.get_properties_by_company, name='get_properties_by_company'),
    path('ajax/check-duplicate-mobile/', views.check_duplicate_mobile, name='check_duplicate_mobile'),
     path('get-available-properties/', views.get_available_properties, name='get_available_properties'),
    path('get-property-details/', views.get_property_details, name='get_property_details'),
    path('campaign/', views.campaign_list, name='campaign-list'),
    path('campaign/edit/', views.campaign_add, name='campaign-add'),             # for add
    path('campaign/edit/<int:Id>/', views.campaign_edit, name='campaign-edit'),
    
    path('import-files/', views.import_file_list, name='import_file_list'),
    path('import/<int:id>/', views.import_data_view, name='import_data_view'), 
    path("import-data/", views.import_data_view, name="import_data_view"),
    
    path('reassign/', views.reassign_alphadata, name='reassign_alphadata'),
    path('alpha-data/list/', views.alpha_data_list, name='alpha_data_list'),
    path('alpha-data/assign/', views.assign_alphadata_to_user, name='assign_alphadata_to_user'),
    path('alpha-data/', views.alphadatalist, name='alphadatalist'),
      path('export-alphadata-xlsx/', views.export_alphadata_xlsx, name='export_alphadata_xlsx'),

    path('my-assignments/', views.my_assignments, name='my_assignments'),
    path('my-assignment/<int:alpha_id>/', views.assignment_detail, name='assignment_detail'),

 path('role/add/', views.add_role_master, name='add_role_master'),
    path('role/edit/<int:id>/', views.edit_role_master, name='edit_role_master'),
    path('role/list/', views.role_list, name='role_list'),

    path('usermaster/add/', views.add_user_master, name='add_user_master'),
    path('usermster/edit/<int:id>/', views.edit_user_master, name='edit_user_master'),
    path('usermaster/list/', views.user_list, name='user_list'),
    
    path('direct-enquiry/add/', views.add_direct_enquiry, name='add_direct_enquiry'),
    path('direct-enquiry/edit/<int:pk>/', views.edit_direct_enquiry, name='edit_direct_enquiry'),
    path('direct-enquiry/list/', views.direct_enquiry_list, name='direct_enquiry_list'),
    path('direct-enquiry/export/',views.export_direct_enquiry_excel,name='export_direct_enquiry_excel'),
    path('alpha-data/auto-assign/', views.auto_assign_to_sales_executives, name='auto_assign_to_sales_executives'),
    path('my-assignment/edit/<int:alpha_id>/', views.assignment_detail_edit, name='assignment_detail_edit'),

    path("history/", views.history_view, name="history"),
    path('companies/', views.company_list, name='company_list'),
    path('companies/add/', views.add_company, name='add_company'),
    path('companies/edit/<int:pk>/', views.edit_company, name='edit_company'),
        path('create-customer-company-property/', 
         views.create_customer_company_property, 
         name='create_customer_company_property'),
       path('admin/salesperson/', views.admin_salesperson_list, name='admin_salesperson_list'),
    path('admin/salesperson/<int:salesperson_id>/', views.admin_salesperson_detail, name='admin_salesperson_detail'),
    path('admin/salesperson/<int:salesperson_id>/export/', views.admin_salesperson_performance_export, name='admin_salesperson_performance_export'),
    # API endpoints for duplicate checking
    path('api/check-customer-mobile/', 
         views.check_customer_mobile, 
         name='check_customer_mobile'),
    
    path('api/check-customer-email/', 
         views.check_customer_email, 
         name='check_customer_email'),
    
    path('api/check-company-name/', 
         views.check_company_name, 
         name='check_company_name'),
        path('properties/', views.property_list, name='property_list'),
    path('properties/add/', views.add_property, name='add_property'),
    path('property/export/', views.export_property_excel, name='export_property_excel'),
    path('properties/edit/<int:pk>/', views.edit_property, name='edit_property'),
path('assignment/<int:alpha_id>/get-properties/', views.get_properties_for_company, name='get_properties_for_company'),
    path('get-properties-by-company/', views.get_properties_by_company, name='get_properties_by_company'),
path(
    'property/<int:property_id>/media/add/',
    views.ajax_add_property_media,
    name='ajax_add_property_media'
),
path(
    'property/media/<int:media_id>/delete/',
    views.delete_property_media,
    name='delete_property_media'
),
path('property/<int:property_id>/brochure/delete/', views.delete_property_brochure, name='delete_property_brochure'),
# urls.py
path(
    'property/share/id/<int:property_id>/',
    views.property_share,
    name='property_share'
),
 path(
        "api/enquiries/",
        views.api_create_enquiry,
        name="api_enquiry_create"
    ),
# PUBLIC PORTAL
path('website-settings/', views.tenant_website_settings, name="tenant_website_settings"),
path('portal/', views.portal_home, name="portal_home"),
path('portal/properties/', views.public_property_list, name="public_property_list"),
path('portal/properties/<slug:website_slug>/', views.public_property_detail, name="public_property_detail"),
path('about/', views.about_page, name='about'),
path('contact/', views.contact_page, name='contact'),
path('services/', views.services_page, name='services'),
path('company/quick-create/', views.company_quick_create, name='company_quick_create'),
# urls.py
path('admin/delete/<str:model_key>/<int:pk>/', views.admin_delete_record, name='admin_delete_record'),
    path(
        "payments/upi/",
        views.upi_payment,
        name="upi_payment"
    ),
    path('admin/', admin.site.urls),
]
