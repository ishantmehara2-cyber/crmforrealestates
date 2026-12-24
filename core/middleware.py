import logging
from .tenant import set_current_tenant, clear_current_tenant

logger = logging.getLogger(__name__)


class TenantMiddleware:
    """
    Middleware that resolves and enforces the active tenant (Company) for each request.

    Resolution Priority:
    1. Custom Domain / Hostname (e.g. customdomain.com)
    2. Subdomain in Hostname (e.g. koltepatil.trimurtiestate.com or koltepatil.localhost:8000)
    3. Session User's Assigned Company (for logged-in staff users)
    4. Super Admin Override (via X-Tenant-ID header or ?tenant_id= query param ONLY for Superusers)
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from .models import Company, UserMaster

        tenant = None
        request.invalid_tenant_domain = False
        request.tenant_mismatch = False

        host = request.get_host().split(':')[0].lower().strip()
        parts = host.split('.')

        # ---------------------------------------------------------------------
        # Step 1: Custom Domain Resolution (Must be Active and Active Provisioning)
        # ---------------------------------------------------------------------
        try:
            tenant = Company.objects.get(custom_domain__iexact=host, IsActive=True, provisioning_status='Active')
        except Company.DoesNotExist:
            pass

        # ---------------------------------------------------------------------
        # Step 2: Subdomain Resolution (Must be Active and Active Provisioning)
        # ---------------------------------------------------------------------
        if not tenant and len(parts) >= 2:
            subdomain = parts[0]
            if subdomain not in ('www', 'localhost', '127', '127.0.0.1', 'testserver'):
                try:
                    tenant = Company.objects.get(subdomain__iexact=subdomain, IsActive=True, provisioning_status='Active')
                except Company.DoesNotExist:
                    try:
                        tenant = Company.objects.get(CompanyName__iexact=subdomain, IsActive=True, provisioning_status='Active')
                    except Company.DoesNotExist:
                        request.invalid_tenant_domain = True

        # ---------------------------------------------------------------------
        # Step 2b: Query Parameter Resolution Fallback
        # ---------------------------------------------------------------------
        if not tenant:
            param_id = request.GET.get('tenant_id') or request.GET.get('company_id') or request.GET.get('tenant')
            if param_id:
                if str(param_id).isdigit():
                    try:
                        tenant = Company.objects.get(pk=int(param_id), IsActive=True, provisioning_status='Active')
                    except Company.DoesNotExist:
                        pass
                else:
                    try:
                        tenant = Company.objects.get(subdomain__iexact=param_id, IsActive=True, provisioning_status='Active')
                    except Company.DoesNotExist:
                        try:
                            tenant = Company.objects.get(CompanyName__iexact=param_id, IsActive=True, provisioning_status='Active')
                        except Company.DoesNotExist:
                            pass

        subdomain_tenant = tenant  # Remember explicit URL-based tenant if resolved

        # ---------------------------------------------------------------------
        # Step 3: Session User's Assigned Company
        # ---------------------------------------------------------------------
        user_email = request.session.get('user_email')
        user_obj = None

        if user_email and not request.session.get('is_customer'):
            try:
                user_obj = UserMaster.objects.select_related('company', 'UserRole').get(
                    Email__iexact=user_email, IsActive=True
                )
            except UserMaster.DoesNotExist:
                pass

        # Check Super Admin status
        is_super_admin = False
        if user_obj:
            if user_obj.id == 2 or (user_obj.UserRole and user_obj.UserRole.RoleTitle.lower().strip() in ('super admin', 'superadmin')):
                is_super_admin = True

        # ---------------------------------------------------------------------
        # Step 4: Super Admin Override (Headers / Query Params / Active Session)
        # ---------------------------------------------------------------------
        if is_super_admin:
            override_id = request.headers.get('X-Tenant-ID') or request.GET.get('tenant_id') or request.GET.get('company_id')
            if request.GET.get('tenant_id') in ('all', '0') or request.GET.get('company_id') in ('all', '0'):
                request.session['active_company_id'] = None
                override_id = None
            elif override_id and str(override_id).lower() not in ('all', '0', 'none'):
                try:
                    request.session['active_company_id'] = int(override_id)
                except ValueError:
                    pass

            session_company_id = request.session.get('active_company_id')
            if session_company_id:
                try:
                    override_tenant_obj = Company.objects.get(pk=session_company_id, IsActive=True, provisioning_status='Active')
                    tenant = override_tenant_obj
                except (Company.DoesNotExist, ValueError):
                    request.session['active_company_id'] = None

        # ---------------------------------------------------------------------
        # Step 5: Enforce User Company & Mismatch Protection
        # ---------------------------------------------------------------------
        if user_obj and not is_super_admin:
            user_company = user_obj.company
            if user_company and user_company.IsActive and (not user_company.provisioning_status or user_company.provisioning_status in ('Active', '')):
                if subdomain_tenant and subdomain_tenant != user_company:
                    # Tenant Mismatch: Regular user attempting to access another tenant's subdomain!
                    request.tenant_mismatch = True
                    tenant = None
                else:
                    tenant = user_company
            elif subdomain_tenant:
                tenant = subdomain_tenant

        # ---------------------------------------------------------------------
        # Step 6: Fallback User Tenant (Session Scoped)
        # ---------------------------------------------------------------------
        if not tenant and user_obj and user_obj.company and user_obj.company.IsActive:
            tenant = user_obj.company

        request.tenant = tenant
        set_current_tenant(tenant)

        try:
            response = self.get_response(request)
        finally:
            clear_current_tenant()

        return response
