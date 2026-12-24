from django.urls import path
from django.views.generic.base import RedirectView
from . import views

app_name = "dashboard"

urlpatterns = [    
    path('superadmin/', views.superadmin_dashboard, name='superadmin_dashboard'),
    path('superadmin/tenants/create/', views.create_saas_tenant, name='create_saas_tenant'),
    path('superadmin/tenants/delete/<int:tenant_id>/', views.delete_saas_tenant, name='delete_saas_tenant'),
    path('superadmin/tenants/delete-bulk/', views.delete_bulk_saas_tenants, name='delete_bulk_saas_tenants'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('salesperson/<int:user_id>/', views.salesperson_detail, name='salesperson_detail'),
    path('dashboard/admin-dashboard/', RedirectView.as_view(url='/dashboard/admin-dashboard/?date_filter=all', permanent=False)),
]
