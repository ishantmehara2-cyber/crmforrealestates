def tenant_branding(request):
    """
    Context processor that injects active tenant branding into template context.
    Strictly isolated per tenant company without fallback or cross-company logo pollution.
    """
    from .tenant_utils import is_superuser_request
    from .models import Company, UserMaster

    is_super = is_superuser_request(request)
    all_companies = Company.objects.filter(IsActive=True).order_by('CompanyName') if is_super else None

    tenant = getattr(request, 'tenant', None)

    # For superadmin: if active_company_id is cleared ('0' or None), tenant context is None (All Organizations view)
    if is_super:
        active_company_id = request.session.get('active_company_id')
        if active_company_id:
            tenant = Company.objects.filter(pk=active_company_id, IsActive=True).first()
        else:
            tenant = None
    elif not tenant and hasattr(request, 'session'):
        user_email = request.session.get('user_email')
        if user_email and not request.session.get('is_customer'):
            user_obj = UserMaster.objects.select_related('company').filter(Email__iexact=user_email, IsActive=True).first()
            if user_obj and user_obj.company and user_obj.company.IsActive:
                tenant = user_obj.company

    if not tenant:
        return {
            'tenant': None,
            'tenant_name': 'Trimurti Estates',
            'primary_color': '#0d6efd',
            'secondary_color': '#6c757d',
            'logo': None,
            'contact_email': None,
            'contact_phone': None,
            'contact_whatsapp': None,
            'address': None,
            'website': None,
            'about_text': None,
            'website_template': 'template_1',
            'is_super_admin': is_super,
            'all_companies': all_companies,
            'active_tenant_id': None,
        }

    return {
        'tenant': tenant,
        'tenant_name': tenant.CompanyName,
        'primary_color': getattr(tenant, 'primary_color', '#0d6efd') or '#0d6efd',
        'secondary_color': getattr(tenant, 'secondary_color', '#6c757d') or '#6c757d',
        'logo': tenant.logo if tenant.logo else None,
        'contact_email': tenant.CompanyEmail,
        'contact_phone': tenant.CompanyContactNo,
        'contact_whatsapp': getattr(tenant, 'whatsapp_no', '') or tenant.CompanyContactNo,
        'address': tenant.CompanyAddress,
        'website': tenant.CompanyWebsite,
        'about_text': getattr(tenant, 'about_text', '') or '',
        'website_template': getattr(tenant, 'website_template', 'template_1') or 'template_1',
        'is_super_admin': is_super,
        'all_companies': all_companies,
        'active_tenant_id': tenant.id,
    }
