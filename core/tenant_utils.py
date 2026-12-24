import logging
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.db.models import Q

logger = logging.getLogger(__name__)


def is_superuser_request(request, user_obj=None):
    """Checks if the request is made by a Super Admin."""
    if hasattr(request, 'user') and request.user.is_authenticated and request.user.is_superuser:
        return True

    if not user_obj and hasattr(request, 'session'):
        from .models import UserMaster
        email = request.session.get('user_email')
        if email:
            user_obj = UserMaster.objects.filter(Email__iexact=email, IsActive=True).first()

    if user_obj:
        if user_obj.id == 2 or (user_obj.UserRole and user_obj.UserRole.RoleTitle.lower().strip() in ('super admin', 'superadmin')):
            return True

    return False


def get_tenant_queryset(queryset, request, company_field='company', allow_unassigned=False):
    """
    Scopes a QuerySet strictly to request.tenant.

    Rules:
    1. Superusers can view all records across tenants (or filter by request.tenant if active).
    2. Tenant users are strictly scoped to `company = request.tenant`.
    3. If `is_test` field exists on the model, test records (is_test=True) are excluded
       from production tenant lists unless `?show_test=true` is passed by an authorized superuser.
    """
    model = queryset.model

    # Check test record exclusion
    has_is_test = hasattr(model, 'is_test')
    show_test = request.GET.get('show_test', 'false').lower() == 'true' if hasattr(request, 'GET') else False

    is_super = is_superuser_request(request)

    if is_super:
        # Superuser mode: if a specific tenant is selected, filter by it, otherwise show all
        if getattr(request, 'tenant', None):
            qs = queryset.filter(**{company_field: request.tenant})
        else:
            qs = queryset.all()

        if has_is_test and not show_test:
            qs = qs.filter(is_test=False)
        return qs

    # Tenant user mode: MUST filter strictly by request.tenant
    tenant = getattr(request, 'tenant', None)
    if not tenant:
        # Unauthenticated or user without tenant assignment -> Empty queryset
        return queryset.none()

    filter_kwargs = {company_field: tenant}
    if allow_unassigned:
        # For certain transition views where unassigned global fallback is allowed
        qs = queryset.filter(Q(**{company_field: tenant}) | Q(**{f"{company_field}__isnull": True}))
    else:
        qs = queryset.filter(**filter_kwargs)

    if has_is_test:
        qs = qs.filter(is_test=False)

    return qs


def verify_tenant_ownership(obj, request, company_field='company'):
    """
    Verifies that the object belongs to the request.tenant.
    Raises Http404 or PermissionDenied if cross-tenant access is attempted.
    """
    if is_superuser_request(request):
        return True

    tenant = getattr(request, 'tenant', None)
    if not tenant:
        raise PermissionDenied("Tenant context required.")

    obj_company = getattr(obj, company_field, None)
    if obj_company and obj_company != tenant:
        logger.warning(f"Cross-tenant access attempt blocked! User tenant: {tenant.id}, Object tenant: {obj_company.id}")
        raise Http404("Object not found.")

    return True


def scope_object_to_tenant(instance, request, company_field='company'):
    """
    Assigns instance.company = request.tenant before saving.
    Prevents tenant users from overriding company_id from form/payload input.
    """
    tenant = getattr(request, 'tenant', None)
    is_super = is_superuser_request(request)

    if not is_super and tenant:
        setattr(instance, company_field, tenant)
    elif is_super and not getattr(instance, company_field, None) and tenant:
        setattr(instance, company_field, tenant)

    return instance
