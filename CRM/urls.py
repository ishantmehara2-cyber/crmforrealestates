"""
URL configuration for CRM project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.urls import path, include
from django.contrib import admin
from django.views.generic import RedirectView
from django.conf import settings
from django.conf.urls.static import static
from dashboard import views as dashboard_views

urlpatterns = [
    path("", RedirectView.as_view(url="/portal/", permanent=False)),

    path('admin/', admin.site.urls),
    path("portal/", include("core.portal_urls")),

    path("crm/", include("core.urls")),            # CRM
    path("dashboard/", include(("dashboard.urls", "dashboard"), namespace="dashboard")),

    # Direct Super Admin root routes
    path("superadmin/", dashboard_views.superadmin_dashboard, name='root_superadmin_dashboard'),
    path("superadmin/tenants/create/", dashboard_views.create_saas_tenant, name='root_create_saas_tenant'),
    path("superadmin/tenants/delete/<int:tenant_id>/", dashboard_views.delete_saas_tenant, name='root_delete_saas_tenant'),
    path("superadmin/tenants/delete-bulk/", dashboard_views.delete_bulk_saas_tenants, name='root_delete_bulk_saas_tenants'),

    path("rentals/", include("rental.urls")),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
