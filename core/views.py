from .models import (
    SectorMaster, Property, Company, StatusMaster, SubStatusMaster, LeadProposal, Attend, 
    AttendHistory, DirectEnquiry, Topic, DataSource, Campaign, AlphaData, ImportTrack, 
    UserMaster, RoleMaster, AssignmentHistory, Assignment,PropertyMedia
)
from .forms import (
    CustomerCompanyPropertyForm, CustomerUpdateForm, AlphaDataForm1, AlphaDataUpdateForm,
    AlphaDataEditForm, TopicForm, DataSourceForm, CampaignForm, DirectEnquiryForm,
    UserMasterForm, ImportTrackForm, RoleMasterForm, AttendForm, CompanyForm, PropertyForm, PropertyMediaForm,
    TenantWebsiteSettingsForm
)
from django.db.models import (
    F, Q, Count, OuterRef, Subquery, FloatField, ExpressionWrapper, Sum, Prefetch, Exists
)
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models.expressions import ExpressionWrapper
from django.db.models.functions import Coalesce
from django.core.paginator import Paginator
from django.contrib.auth import logout
from django.core.mail import send_mail
from django.http import JsonResponse, HttpResponse, HttpResponseRedirect
from django.contrib import messages
from django.utils import timezone
from django.urls import reverse, reverse_lazy
from datetime import timedelta
from datetime import datetime
from django.db import models, transaction
from core.services.homefirst_sync import sync_property_to_thf, delete_property_from_thf
from itertools import cycle
import pandas as pd
import hashlib
import os
import json
import logging
from django.core.mail import EmailMessage
from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.template.loader import render_to_string
from io import BytesIO
from urllib.parse import quote
from .serializers import DirectEnquirySerializer
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import DirectEnquirySerializer


from .tenant_utils import get_tenant_queryset, verify_tenant_ownership, scope_object_to_tenant, is_superuser_request

# Setup logger
logger = logging.getLogger(__name__)

# =======================================================================================
# Helper Functions
# =======================================================================================
def hex_password(raw_password):
    """Hash password using SHA256"""
    return hashlib.sha256(raw_password.encode('utf-8')).hexdigest()

def is_admin_user(user):
    """Check if user has admin/master access"""
    return bool(user.UserRole and user.UserRole.CanAccessMaster)

def get_logged_in_user(request):
    """Get logged in staff user from session, Django admin superuser, or SSO token."""
    from django.core import signing

    # Check for Superadmin SSO Token in URL
    sso_key = request.GET.get('sso_key')
    if sso_key:
        try:
            data = signing.loads(sso_key, max_age=3600)
            email = data.get('user_email')
            if email:
                admin_user = UserMaster.objects.filter(Email__iexact=email, IsActive=True).first()
                if admin_user:
                    request.session['user_id'] = admin_user.id
                    request.session['user_name'] = admin_user.UserName
                    request.session['user_email'] = admin_user.Email
                    request.session['user_role'] = admin_user.UserRole.RoleTitle.lower() if admin_user.UserRole else ''
                    request.session['is_customer'] = False
                    return admin_user
        except Exception:
            pass

    # Allow Django Superusers (logged in via /admin/) seamless access across all workspaces
    if hasattr(request, 'user') and request.user.is_authenticated and request.user.is_superuser:
        admin_user = UserMaster.objects.filter(Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin') | Q(UserRole__RoleTitle__iexact='superadmin')).first()
        if not admin_user:
            admin_user = UserMaster.objects.filter(IsActive=True).first()
        if admin_user:
            return admin_user

    # Resolve via user_email session
    user_email = request.session.get('user_email')
    if not user_email:
        return redirect('core:login')
    
    try:
        user = UserMaster.objects.get(Email=user_email, IsActive=True)
        return user
    except UserMaster.DoesNotExist:
        if request.session.get('is_customer'):
            return redirect('core:portal_home')
        request.session.flush()
        return redirect('core:login')

def get_logged_in_customer(request):
    """Get logged in customer from session."""
    from .models import Customer
    user_email = request.session.get('user_email')
    if not user_email or not request.session.get('is_customer'):
        return redirect('core:login')

    customer = Customer.objects.filter(customer_email=user_email, IsActive=True).first()
    if customer:
        return customer
    request.session.flush()
    return redirect('core:login')

def is_sales_exec(user):
    """Check if user is sales executive"""
    return user.UserRole and user.UserRole.RoleTitle == "Sales"

def check_duplicate_contacts_simple(data):
    """Check for existing contacts with matching mobile/email"""
    result = {
        'exists': False,
        'matches': []
    }
    
    mobile = data.get('customer_mobile', '')
    email = data.get('customer_email', '')
    
    # Clean mobile number
    mobile_cleaned = ''.join(filter(str.isdigit, str(mobile))) if mobile else ''
    
    # Check AlphaData for duplicates
    duplicates = AlphaData.objects.none()
    
    if mobile_cleaned:
        duplicates = AlphaData.objects.filter(
            customer_mobile=mobile_cleaned,
            IsActive=True
        )
    
    if email:
        duplicates = duplicates | AlphaData.objects.filter(
            customer_email__iexact=email,
            IsActive=True
        )
    
    duplicates = duplicates.distinct()[:3]
    
    if duplicates.exists():
        result['exists'] = True
        result['matches'] = [
            f"{d.customer_name or 'No Name'} ({d.customer_mobile or d.customer_email})" 
            for d in duplicates
        ]
    
    return result

def create_assignment_for_enquiry(enquiry, user):
    """Create Assignment record for the newly created AlphaData"""
    try:
        # Find the AlphaData record created by the save() method
        alpha_data = AlphaData.objects.filter(
            customer_name=enquiry.customer_name,
            customer_mobile=enquiry.customer_mobile,
            CreatedBy=user
        ).first()
        
        if alpha_data:
            # Create Assignment
            Assignment.objects.create(
                alpha_data=alpha_data,
                assign_to=user,
                assign_by=user,
                remark=f"Created from direct enquiry on {timezone.now().date()}",
                is_active=True
            )
            return True
    except Exception as e:
        logger.error(f"Error creating assignment: {e}")
    
    return False

# =======================================================================================
# Company Views
# =======================================================================================
def company_list(request):
    """List all companies with filters"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Get filter parameters
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    # Base queryset
    companies = Company.objects.all().order_by('CompanyName')
    
    # Apply filters
    if search_query:
        companies = companies.filter(
            Q(CompanyName__icontains=search_query) |
            Q(CompanySector__icontains=search_query)
        )
    
    if status_filter == 'active':
        companies = companies.filter(IsActive=True)
    elif status_filter == 'inactive':
        companies = companies.filter(IsActive=False)
    
    # Calculate counts
    active_count = companies.filter(IsActive=True).count()
    
    # Pagination
    paginator = Paginator(companies, 20)
    page_number = request.GET.get('page')
    page_companies = paginator.get_page(page_number)
    
    context = {
        'user': user,
        'companies': page_companies,
        'active_count': active_count,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    
    return render(request, 'core/company-list.html', context)

def add_company(request):
    """Add new company"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == 'POST':
        form = CompanyForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    company = form.save(commit=False)
                    company.CreatedBy = user
                    company.ModifiedBy = user
                    company.save()
                    
                    messages.success(request, 'Company added successfully!')
                    return redirect('core:company_list')
            except Exception as e:
                messages.error(request, f'Error adding company: {str(e)}')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CompanyForm()
    
    context = {
        'user': user,
        'form': form,
        'title': 'Add New Reference/Company',
        'edit_mode': False
    }
    return render(request, 'core/company-form.html', context)

def edit_company(request, pk):
    """Edit existing company"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    company = get_object_or_404(Company, pk=pk)
    
    if request.method == 'POST':
        form = CompanyForm(request.POST, instance=company)
        if form.is_valid():
            try:
                with transaction.atomic():
                    company = form.save(commit=False)
                    company.ModifiedBy = user
                    company.save()
                    
                    messages.success(request, 'Company updated successfully!')
                    return redirect('core:company_list')
            except Exception as e:
                messages.error(request, f'Error updating company: {str(e)}')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CompanyForm(instance=company)
    
    context = {
        'user': user,
        'form': form,
        'title': 'Edit Company',
        'company': company,
        'edit_mode': True
    }
    return render(request, 'core/company-form.html', context)

# =======================================================================================
# Property Views
# =======================================================================================
def property_list(request):
    """List all properties with filters strictly scoped to active tenant"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    properties = get_tenant_queryset(
        Property.objects.filter(IsActive=True).select_related('company'), request
    ).order_by('-CreatedTs')

    # Get filter parameters
    search_query = request.GET.get('search', '')
    category_filter = request.GET.get('category', '')
    company_filter = request.GET.get('company', '')
    status_filter = request.GET.get('status', '')
    
    # Apply filters
    if search_query:
        properties = properties.filter(
            Q(property_name__icontains=search_query) |
            Q(property_code__icontains=search_query)
        )
    
    if category_filter:
        properties = properties.filter(property_category=category_filter)
    
    if company_filter:
        properties = properties.filter(company_id=company_filter)
    
    if status_filter:
        properties = properties.filter(sales_status=status_filter)
    
    # Get companies for filter dropdown
    if is_superuser_request(request):
        companies = Company.objects.filter(IsActive=True)
    else:
        tenant = getattr(request, 'tenant', None)
        companies = Company.objects.filter(id=tenant.id) if tenant else Company.objects.none()
    
    # Get choice values for filters
    unit_type_choices = Property.UNIT_TYPE_CHOICES
    availability_choices = Property.AVAILABILITY_STATUS_CHOICES
    
    # Pagination
    paginator = Paginator(properties, 12)
    page_number = request.GET.get('page')
    page_properties = paginator.get_page(page_number)
    
    context = {
        'user': user,
        'properties': page_properties,
        'companies': companies,
        'search_query': search_query,
        'category_filter': category_filter,
        'active_company': company_filter,
        'status_filter': status_filter,
        'unit_type_choices': unit_type_choices,
        'availability_choices': availability_choices,
    }
    
    return render(request, 'core/property-list.html', context)

def save_property_image_media(property_obj, image_file, is_cover=False, title=None):
    """
    Saves an uploaded image file for a property as PropertyMedia.
    Saves file to local media storage so images render reliably in <img> tags.
    """
    from django.core.files.storage import default_storage

    # Save file to local media storage
    file_path = default_storage.save(f"property_images/{property_obj.id}_{image_file.name}", image_file)
    local_url = default_storage.url(file_path)

    drive_file_id = ""
    # Try uploading to Google Drive as secondary backup if available
    try:
        folder_id = get_property_folder(property_obj)
        drive_file_id, _ = upload_file_return_ids(image_file, folder_id)
    except Exception as e:
        logger.warning(f"Google Drive backup skipped for image {image_file.name}: {e}")

    has_cover = PropertyMedia.objects.filter(property=property_obj, is_cover=True, IsActive=True).exists()
    if is_cover or not has_cover:
        PropertyMedia.objects.filter(property=property_obj, is_cover=True).update(is_cover=False)
        is_cover = True

    media_obj = PropertyMedia.objects.create(
        property=property_obj,
        media_type='image',
        title=title or image_file.name,
        google_drive_url=local_url,
        drive_file_id=drive_file_id or None,
        is_cover=is_cover,
        IsActive=True
    )
    return media_obj

def add_property(request):
    """Add new property with automatic tenant scoping"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    initial_data = {
        'contact_name': f"{user.UserName}".strip(),
        'contact_email': user.Email,
        'contact_phone': getattr(user, 'PrimaryContact', ''),
        'contact_whatsapp': getattr(user, 'PrimaryContact', ''),
    }

    tenant = getattr(request, 'tenant', None)
    company_id = request.GET.get('company')
    
    if company_id:
        try:
            company = Company.objects.get(id=company_id)
            initial_data['company'] = company
        except Company.DoesNotExist:
            pass
    elif tenant:
        initial_data['company'] = tenant

    if request.method == 'POST':
        form = PropertyForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                with transaction.atomic():
                    property_obj = form.save(commit=False)
                    property_obj.CreatedBy = user
                    property_obj.ModifiedBy = user
                    scope_object_to_tenant(property_obj, request)

                    new_type = form.cleaned_data.get('new_project_type', '').strip()
                    if new_type:
                        property_obj.project_type = new_type

                    # Auto-generate property code if not provided
                    if not property_obj.property_code:
                        last_property = Property.objects.order_by('-id').first()
                        last_id = last_property.id if last_property else 0
                        property_obj.property_code = f"PROP-{last_id + 1:04d}"
                    
                    property_obj.save()
                    form.save_m2m()
                    brochure = form.cleaned_data.get('brochure_file')
                    if brochure:
                        try:
                            folder_id = get_property_folder(property_obj)
                            file_id, drive_url = upload_file_return_ids(brochure, folder_id)
                            property_obj.brochure_drive_url = drive_url
                            property_obj.brochure_drive_file_id = file_id
                            property_obj.save(update_fields=['brochure_drive_url', 'brochure_drive_file_id'])
                        except Exception as b_err:
                            logger.error(f"Error uploading brochure: {b_err}")

                    # Save uploaded property images
                    image_files = request.FILES.getlist('property_images')
                    for idx, img_file in enumerate(image_files):
                        try:
                            save_property_image_media(property_obj, img_file, is_cover=(idx == 0))
                        except Exception as img_err:
                            logger.error(f"Error uploading property image {img_file.name}: {img_err}")

                    transaction.on_commit(lambda: sync_property_to_thf(property_obj.id))

                    messages.success(request, 'Property added successfully!')
                    return redirect('core:property_list')
            except Exception as e:
                messages.error(request, f'Error adding property: {str(e)}')
                logger.error(f"Error adding property: {e}")
        else:
            print("FORM ERRORS:", form.errors)
            logger.error(f"Property form errors: {form.errors}")        
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PropertyForm(initial=initial_data)
    
    if is_superuser_request(request):
        companies = Company.objects.filter(IsActive=True)
    else:
        companies = Company.objects.filter(id=tenant.id) if tenant else Company.objects.none()

    context = {
        'user': user,
        'form': form,
        'title': 'Add New Property',
        'edit_mode': False,
        'companies': companies,
    }
    return render(request, 'core/property-form.html', context)

def edit_property(request, pk):
    """Edit existing property with ownership verification"""
    user = get_logged_in_user(request)
    media_form = PropertyMediaForm()
    if not isinstance(user, UserMaster):
        return user
    
    property_obj = get_object_or_404(Property, pk=pk)
    verify_tenant_ownership(property_obj, request)

    if request.method == 'POST':
        form = PropertyForm(request.POST, request.FILES, instance=property_obj)
        if form.is_valid():
            try:
                with transaction.atomic():
                    property_obj = form.save(commit=False)
                    property_obj.ModifiedBy = user
                    scope_object_to_tenant(property_obj, request)
                    brochure = form.cleaned_data.get('brochure_file')
                    if brochure:
                        try:
                            folder_id = get_property_folder(property_obj)
                            file_id, drive_url = upload_file_return_ids(brochure, folder_id)
                            property_obj.brochure_drive_url = drive_url
                            property_obj.brochure_drive_file_id = file_id
                        except Exception as b_err:
                            logger.error(f"Error uploading brochure: {b_err}")
 
                    property_obj.save()
                    form.save_m2m()

                    # Save uploaded property images
                    image_files = request.FILES.getlist('property_images')
                    has_cover = property_obj.media.filter(is_cover=True, IsActive=True).exists()
                    for idx, img_file in enumerate(image_files):
                        try:
                            save_property_image_media(property_obj, img_file, is_cover=(idx == 0 and not has_cover))
                        except Exception as img_err:
                            logger.error(f"Error uploading property image {img_file.name}: {img_err}")

                    transaction.on_commit(lambda: sync_property_to_thf(property_obj.id))

                    messages.success(request, 'Property updated successfully!')
                    return redirect('core:property_list')
            except Exception as e:
                messages.error(request, f'Error updating property: {str(e)}')
                logger.error(f"Error updating property: {e}")
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PropertyForm(instance=property_obj)
    
    context = {
        'user': user,
        'form': form,
        'media_form': media_form,        
        'title': 'Edit Property',
        'property': property_obj,
        'edit_mode': True,
        'companies': Company.objects.filter(IsActive=True),
    }
    return render(request, 'core/property-form.html', context)

def add_property_media(request, property_id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    property_obj = get_object_or_404(Property, id=property_id)

    if request.method == 'POST':
        form = PropertyMediaForm(request.POST, request.FILES)
        if form.is_valid():
            media = form.save(commit=False)
            media.property = property_obj

            uploaded = form.cleaned_data.get('uploaded_file')
            if uploaded:
                from django.core.files.storage import default_storage
                file_path = default_storage.save(f"property_images/{property_obj.id}_{uploaded.name}", uploaded)
                local_url = default_storage.url(file_path)
                file_id = ""

                try:
                    folder_id = get_property_folder(property_obj)
                    file_id, _ = upload_file_return_ids(uploaded, folder_id)
                except Exception as e:
                    logger.warning(f"Drive backup skipped for {uploaded.name}: {e}")

                media.google_drive_url = local_url
                media.drive_file_id = file_id or None

            if media.is_cover:
                PropertyMedia.objects.filter(property=property_obj, is_cover=True).update(is_cover=False)

            media.save()

            # Sync the updated property (including new media) to THF
            sync_property_to_thf(property_obj.id)

            messages.success(request, "Media added successfully")
        else:
            messages.error(request, "Invalid media details")

    return redirect('core:edit_property', pk=property_id)

# views.py
def property_share(request, property_id):

    property_obj = get_object_or_404(Property, id=property_id, IsActive=True)

    cover_media = property_obj.media.filter(
        is_cover=True,
        IsActive=True
    ).first()

    # Build the public portal URL from website_slug instead of current request path
    portal_path = reverse('core:public_property_detail', kwargs={'website_slug': property_obj.website_slug})
    share_url = request.build_absolute_uri(portal_path)

    whatsapp_message = f"""
🏠 *{property_obj.property_name}*

📍 Location: {property_obj.locality}, {property_obj.city}
🏢 Type: {property_obj.unit_type}
📐 Area: {property_obj.super_builtup_area} {property_obj.area_unit}
💰 Price: {property_obj.get_price_display()}

✨ Highlights:
{property_obj.short_description or 'Well-maintained premium property'}

🔗 View Details:
{share_url}
"""

    context = {
        'property': property_obj,
        'cover_media': cover_media,
        'whatsapp_text': quote(whatsapp_message),
        'share_url': share_url
    }
    return render(request, 'core/property-share.html', context)

# =======================================================================================
# Direct Enquiry Views
# =======================================================================================
def direct_enquiry_list(request):
    """List all direct enquiries with filters and pagination"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Base queryset scoped strictly to tenant
    enquiries_qs = get_tenant_queryset(
        DirectEnquiry.objects.filter(IsActive=True), request
    ).select_related(
        'DataSource', 'CreatedBy', 'InsertedBy'
    ).order_by('-CreatedTs')
    
    # Get filter parameters
    data_source_filter = request.GET.get('data_source')
    if not (user.UserRole and user.UserRole.CanAccessMaster):
        enquiries_qs = enquiries_qs.filter(InsertedBy=user)    
    
    # Apply filters
    if data_source_filter:
        enquiries_qs = enquiries_qs.filter(
            DataSource__DataSourceName=data_source_filter
        )
    
    # -------------------------
    # PAGINATION (after filters)
    # -------------------------
    paginator = Paginator(enquiries_qs, 10)  # 👈 10 records per page
    page_number = request.GET.get('page')
    enquiries = paginator.get_page(page_number)
    
    # Get data for filters
    data_sources = DataSource.objects.filter(IsActive=True)
    
    context = {
        'user': user,
        'enquiries': enquiries,  # 👈 now a Page object
        'data_sources': data_sources,
        'active_data_source': data_source_filter,
    }
    
    return render(request, 'core/direct-enquiry-list.html', context)
    
def add_direct_enquiry(request):
    """Add new direct enquiry"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == 'POST':
        form = DirectEnquiryForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Check for duplicates
                    '''
                    duplicate_check = check_duplicate_contacts_simple(form.cleaned_data)
                    if duplicate_check['exists']:
                        duplicate_msg = "<br>".join([f"• {match}" for match in duplicate_check['matches']])
                        messages.warning(request, 
                            f"""<div class='alert alert-warning'>
                                <h5><i class='bi bi-exclamation-triangle'></i> Duplicate Found!</h5>
                                <p class='mb-0'>Matching records found:<br>{duplicate_msg}</p>
                            </div>""", extra_tags='safe')
                        
                        return render(request, 'core/direct-enquiry-form.html', {
                            'form': form,
                            'edit': False,
                            'user': user,
                        })
                    '''
                    # Validate company-property relationship
                    company = form.cleaned_data.get('company')
                    property_obj = form.cleaned_data.get('property')
                    customer_budget = form.cleaned_data.get('customer_budget')
                    preference = form.cleaned_data.get('preference')
                    other_preference = form.cleaned_data.get('other_preference')
                    remarks = form.cleaned_data.get('remarks')
                    
                    if property_obj and company:
                        if property_obj.company != company:
                            messages.error(request, 
                                f"""<div class='alert alert-danger'>
                                    <h5><i class='bi bi-x-circle'></i> Invalid Property!</h5>
                                    <p class='mb-0'>Selected property does not belong to the selected company.</p>
                                </div>""", extra_tags='safe')
                            return render(request, 'core/direct-enquiry-form.html', {
                                'form': form,
                                'edit': False,
                                'user': user,
                            })
                    
                    # Check if property is available
                    if property_obj:
                        if property_obj.availability_status in ['sold', 'rented']:
                            messages.error(request, 
                                f"""<div class='alert alert-danger'>
                                    <h5><i class='bi bi-x-circle'></i> Property Not Available!</h5>
                                    <p class='mb-0'>Property '{property_obj.property_name}' is already {property_obj.availability_status}.</p>
                                </div>""", extra_tags='safe')
                            return render(request, 'core/direct-enquiry-form.html', {
                                'form': form,
                                'edit': False,
                                'user': user,
                            })
                        
                        # Check if property is reserved for another customer
                        if property_obj.availability_status == 'reserved' and property_obj.reserved_for:
                            # Check if it's reserved for this customer (based on mobile)
                            alpha_data = AlphaData.objects.filter(
                                customer_mobile=form.cleaned_data['customer_mobile'],
                                IsActive=True
                            ).first()
                            
                            if not alpha_data or property_obj.reserved_for != alpha_data:
                                messages.error(request, 
                                    f"""<div class='alert alert-danger'>
                                        <h5><i class='bi bi-x-circle'></i> Property Already Reserved!</h5>
                                        <p class='mb-0'>Property '{property_obj.property_name}' is already reserved for {property_obj.reserved_for.customer_name}.</p>
                                    </div>""", extra_tags='safe')
                                return render(request, 'core/direct-enquiry-form.html', {
                                    'form': form,
                                    'edit': False,
                                    'user': user,
                                })
                    

                    # Save the enquiry
                    enquiry = form.save(commit=False)
                    enquiry.CreatedBy = user
                    enquiry.InsertedBy = user
                    enquiry.save()
                    
                    # Prepare success message
                    success_html = f"""<div class='alert alert-success'>
                        <h5><i class='bi bi-check-circle'></i> Successfully Created!</h5>
                        <ul class='mb-0'>"""
                    
                    success_html += f"<li><strong>Customer:</strong> {enquiry.customer_name}</li>"
                    success_html += f"<li><strong>Mobile:</strong> {enquiry.customer_mobile}</li>"
                    
                    if enquiry.customer_email:
                        success_html += f"<li><strong>Email:</strong> {enquiry.customer_email}</li>"
                    
                    if enquiry.company:
                        success_html += f"<li><strong>Company:</strong> {enquiry.company.CompanyName}</li>"
                    
                    if enquiry.property:
                        success_html += f"<li><strong>Property:</strong> {enquiry.property.property_name}</li>"
                        success_html += f"<li><strong>Property Status:</strong> Reserved until {enquiry.property.reserved_until.strftime('%d %b %Y')}</li>"
                        success_html += f"<li><strong>Property Restricted:</strong> Yes (This property is now exclusive to this customer)</li>"
                    else:
                        success_html += f"<li><strong>Property:</strong> No property selected</li>"
                    
                    success_html += f"<li><strong>Assigned to:</strong> You ({user.UserName})</li>"
                    success_html += f"<li><strong>Status:</strong> New Lead created in system</li>"
                    success_html += "</ul></div>"
                    
                    messages.success(request, success_html, extra_tags='safe')
                    return redirect('core:direct_enquiry_list')
                    
            except Exception as e:
                messages.error(request, 
                    f"""<div class='alert alert-danger'>
                        <h5><i class='bi bi-exclamation-triangle'></i> Error!</h5>
                        <p class='mb-0'>Failed to save enquiry: {str(e)}</p>
                    </div>""", extra_tags='safe')
                logger.error(f"Error saving direct enquiry: {e}")
        else:
            messages.error(request, 
                f"""<div class='alert alert-danger'>
                    <h5><i class='bi bi-exclamation-triangle'></i> Form Errors!</h5>
                    <p class='mb-0'>Please correct the errors below.</p>
                </div>""", extra_tags='safe')
    else:
        form = DirectEnquiryForm()
    
    return render(request, 'core/direct-enquiry-form.html', {
        'form': form,
        'edit': False,
        'user': user
    })

def edit_direct_enquiry(request, pk):
    """Edit existing direct enquiry"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    enquiry = get_object_or_404(DirectEnquiry, pk=pk)
    
    if request.method == 'POST':
        form = DirectEnquiryForm(request.POST, instance=enquiry)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Get old data before update
                    old_property = enquiry.property
                    old_company = enquiry.company
                    
                    # Validate company-property relationship
                    company = form.cleaned_data.get('company')
                    property_obj = form.cleaned_data.get('property')
                    
                    if property_obj and company:
                        if property_obj.company != company:
                            messages.error(request, 
                                f"""<div class='alert alert-danger'>
                                    <h5><i class='bi bi-x-circle'></i> Invalid Property!</h5>
                                    <p class='mb-0'>Selected property does not belong to the selected company.</p>
                                </div>""", extra_tags='safe')
                            return render(request, 'core/direct-enquiry-form.html', {
                                'form': form,
                                'edit': True,
                                'user': user,
                                'enquiry': enquiry
                            })
                    
                    # Check if changing company when property is selected
                    if old_company != company and property_obj:
                        messages.error(request, 
                            f"""<div class='alert alert-danger'>
                                <h5><i class='bi bi-x-circle'></i> Company Change Not Allowed!</h5>
                                <p class='mb-0'>Cannot change company when property is selected. Please release property first.</p>
                            </div>""", extra_tags='safe')
                        return render(request, 'core/direct-enquiry-form.html', {
                            'form': form,
                            'edit': True,
                            'user': user,
                            'enquiry': enquiry
                        })
                    
                    # Check if property is available
                    if property_obj and property_obj != old_property:
                        if property_obj.availability_status in ['sold', 'rented']:
                            messages.error(request, 
                                f"""<div class='alert alert-danger'>
                                    <h5><i class='bi bi-x-circle'></i> Property Not Available!</h5>
                                    <p class='mb-0'>Property '{property_obj.property_name}' is already {property_obj.availability_status}.</p>
                                </div>""", extra_tags='safe')
                            return render(request, 'core/direct-enquiry-form.html', {
                                'form': form,
                                'edit': True,
                                'user': user,
                                'enquiry': enquiry
                            })
                        
                        # Check if property is reserved for another customer
                        if property_obj.availability_status == 'reserved' and property_obj.reserved_for:
                            # Find AlphaData for this customer
                            alpha_data = AlphaData.objects.filter(
                                customer_mobile=form.cleaned_data['customer_mobile'],
                                IsActive=True
                            ).first()
                            
                            if not alpha_data or property_obj.reserved_for != alpha_data:
                                messages.error(request, 
                                    f"""<div class='alert alert-danger'>
                                        <h5><i class='bi bi-x-circle'></i> Property Already Reserved!</h5>
                                        <p class='mb-0'>Property '{property_obj.property_name}' is already reserved for {property_obj.reserved_for.customer_name}.</p>
                                    </div>""", extra_tags='safe')
                                return render(request, 'core/direct-enquiry-form.html', {
                                    'form': form,
                                    'edit': True,
                                    'user': user,
                                    'enquiry': enquiry
                                })
                    
                    # Save the enquiry
                    enquiry = form.save(commit=False)
                    enquiry.ModifiedBy = user
                    enquiry.save()
                    
                    # Prepare success message
                    success_html = f"""<div class='alert alert-success'>
                        <h5><i class='bi bi-check-circle'></i> Successfully Updated!</h5>
                        <ul class='mb-0'>"""
                    
                    success_html += f"<li><strong>Customer:</strong> {enquiry.customer_name}</li>"
                    success_html += f"<li><strong>Mobile:</strong> {enquiry.customer_mobile}</li>"
                    
                    if enquiry.customer_email:
                        success_html += f"<li><strong>Email:</strong> {enquiry.customer_email}</li>"
                    
                    if enquiry.company:
                        success_html += f"<li><strong>Company:</strong> {enquiry.company.CompanyName}</li>"
                    
                    if enquiry.property:
                        success_html += f"<li><strong>Property:</strong> {enquiry.property.property_name}</li>"
                        
                        if old_property != enquiry.property:
                            success_html += f"<li><strong>Property Changed:</strong> Yes (Old property released)</li>"
                        
                        success_html += f"<li><strong>Property Status:</strong> Reserved until {enquiry.property.reserved_until.strftime('%d %b %Y')}</li>"
                        success_html += f"<li><strong>Property Restricted:</strong> Yes (Exclusive to this customer)</li>"
                    else:
                        success_html += f"<li><strong>Property:</strong> No property selected</li>"
                        if old_property:
                            success_html += f"<li><strong>Property Released:</strong> Yes (Old property is now available)</li>"
                    
                    success_html += f"<li><strong>Status Updated:</strong> New Lead record updated</li>"
                    success_html += "</ul></div>"
                    
                    messages.success(request, success_html, extra_tags='safe')
                    return redirect('core:direct_enquiry_list')
                    
            except Exception as e:
                messages.error(request, 
                    f"""<div class='alert alert-danger'>
                        <h5><i class='bi bi-exclamation-triangle'></i> Error!</h5>
                        <p class='mb-0'>Failed to update enquiry: {str(e)}</p>
                    </div>""", extra_tags='safe')
                logger.error(f"Error updating direct enquiry: {e}")
        else:
            messages.error(request, 
                f"""<div class='alert alert-danger'>
                    <h5><i class='bi bi-exclamation-triangle'></i> Form Errors!</h5>
                    <p class='mb-0'>Please correct the errors below.</p>
                </div>""", extra_tags='safe')
    else:
        form = DirectEnquiryForm(instance=enquiry)

    return render(
        request, 
        'core/direct-enquiry-form.html', 
        {
            'form': form, 
            'edit': True, 
            'user': user,
            'enquiry': enquiry
        }
    )


def export_direct_enquiry_excel(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    # Base queryset
    enquiries = DirectEnquiry.objects.select_related(
        'DataSource', 'CreatedBy'
    ).order_by('-CreatedTs')

    # Apply same filters as list page
    data_source_filter = request.GET.get('data_source')
    if data_source_filter:
        enquiries = enquiries.filter(
            DataSource__DataSourceName=data_source_filter
        )

    rows = []
    for e in enquiries:
        rows.append({
            'Customer Name': e.customer_name,
            'Email': e.customer_email or '',
            'Mobile': e.customer_mobile,
            'Budget': e.customer_budget or '',
            'Preference': e.preference or '',
            'Other Preference': e.other_preference or '',
            'Transaction Type': e.transaction_type or '',   # NEW
            'Remarks': e.remarks or '',
            'Data Source': e.DataSource.DataSourceName if e.DataSource else '',
            'Created By': e.CreatedBy.UserName if e.CreatedBy else 'System',
            'Created At': e.CreatedTs.strftime('%d-%m-%Y %H:%M')
        })

    df = pd.DataFrame(rows)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = (
        'attachment; filename=Direct_Enquiries.xlsx'
    )

    df.to_excel(response, index=False)
    return response


# =======================================================================================
# AJAX Views for Direct Enquiry
# =======================================================================================
@csrf_exempt
def get_available_properties(request):
    """Get available properties for a company"""
    tenant = getattr(request, 'tenant', None)
    if not is_superuser_request(request) and tenant:
        company_id = tenant.id
    else:
        company_id = request.GET.get('company_id')
    
    if not company_id:
        return JsonResponse({'error': 'Company ID required'}, status=400)
    
    try:
        # Get ONLY available properties
        properties = Property.objects.filter(
            company_id=company_id,
            IsActive=True,
            availability_status='available'
        ).order_by('property_name')
        
        property_list = []
        for prop in properties:
            property_list.append({
                'id': prop.id,
                'property_name': prop.property_name,
                'property_code': prop.property_code,
                'price': str(prop.price) if prop.price else 'Not set',
                'unit_type': prop.get_unit_type_display(),
                'super_builtup_area': str(prop.super_builtup_area) if prop.super_builtup_area else '',
                'bedrooms': prop.bedrooms,
                'bathrooms': prop.bathrooms
            })
        
        return JsonResponse({
            'properties': property_list,
            'count': len(property_list)
        })
        
    except Exception as e:
        logger.error(f"Error getting available properties: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def get_property_details(request):
    """Get details of a specific property"""
    property_id = request.GET.get('property_id')
    
    if not property_id:
        return JsonResponse({'error': 'Property ID required'}, status=400)
    
    try:
        prop = Property.objects.get(id=property_id)
        
        # Format price
        price = 'Not set'
        if prop.price:
            price = f"{prop.price:,.2f}"
        
        # Format area
        area = ''
        if prop.super_builtup_area:
            area = f"{prop.super_builtup_area}"
        
        # Calculate days left if reserved
        days_left = 0
        reserved_until_formatted = ''
        if prop.availability_status == 'reserved' and prop.reserved_until:
            now = timezone.now()
            if prop.reserved_until > now:
                days_left = (prop.reserved_until - now).days
            reserved_until_formatted = prop.reserved_until.strftime('%d %b %Y')
        
        return JsonResponse({
            'id': prop.id,
            'property_name': prop.property_name,
            'property_code': prop.property_code,
            'property_type': f"{prop.get_property_category_display()} - {prop.get_property_sub_type_display()}",
            'unit_type': prop.get_unit_type_display(),
            'price': price,
            'area': area,
            'area_unit': prop.get_area_unit_display(),
            'bedrooms': prop.bedrooms,
            'bathrooms': prop.bathrooms,
            'availability_status': prop.availability_status,
            'reserved_until': prop.reserved_until.isoformat() if prop.reserved_until else None,
            'reserved_until_formatted': reserved_until_formatted,
            'days_left': days_left,
            'furnishing_status': prop.get_furnishing_status_display(),
            'transaction_type': prop.get_transaction_type_display()
        })
        
    except Property.DoesNotExist:
        return JsonResponse({'error': 'Property not found'}, status=404)
    except Exception as e:
        logger.error(f"Error getting property details: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def get_all_properties(request):
    """Get all properties for a company (for modal display)"""
    tenant = getattr(request, 'tenant', None)
    if not is_superuser_request(request) and tenant:
        company_id = tenant.id
    else:
        company_id = request.GET.get('company_id')
    
    if not company_id:
        return JsonResponse({'error': 'Company ID required'}, status=400)
    
    try:
        company = Company.objects.get(id=company_id)
        
        # Get ALL properties for this company (including unavailable ones)
        properties = Property.objects.filter(
            company=company,
            IsActive=True
        ).order_by('property_name')
        
        # Context for template
        context = {
            'properties': properties,
            'company': company
        }
        
        # Render HTML
        html = render_to_string('core/properties_list_modal.html', context)
        
        return JsonResponse({
            'html': html,
            'count': properties.count()
        })
        
    except Company.DoesNotExist:
        return JsonResponse({'error': 'Company not found'}, status=404)
    except Exception as e:
        logger.error(f"Error getting all properties: {e}")
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
def check_duplicate_mobile(request):
    """Check if mobile number already exists in the system"""
    mobile = request.GET.get('mobile', '').strip()
    exclude_id = request.GET.get('exclude_id', '')
    
    if not mobile:
        return JsonResponse({'exists': False, 'customers': []})
    
    # Clean mobile number (keep only digits)
    mobile_cleaned = ''.join(filter(str.isdigit, mobile))
    
    # Check in DirectEnquiry
    direct_enquiries = DirectEnquiry.objects.filter(customer_mobile=mobile_cleaned)
    if exclude_id:
        direct_enquiries = direct_enquiries.exclude(id=exclude_id)
    
    # Check in AlphaData
    alpha_data = AlphaData.objects.filter(customer_mobile=mobile_cleaned, IsActive=True)
    
    customers = []
    
    # Add DirectEnquiry results
    for enquiry in direct_enquiries:
        customers.append({
            'type': 'Direct Enquiry',
            'name': enquiry.customer_name or 'No Name',
            'mobile': enquiry.customer_mobile,
            'company': enquiry.company.CompanyName if enquiry.company else 'No Company',
            'property': enquiry.property.property_name if enquiry.property else 'No Property',
            'id': enquiry.id,
            'created': enquiry.CreatedTs.strftime('%Y-%m-%d')
        })
    
    # Add AlphaData results
    for alpha in alpha_data:
        customers.append({
            'type': 'Alpha Data',
            'name': alpha.customer_name or 'No Name',
            'mobile': alpha.customer_mobile,
            'company': alpha.company.CompanyName if alpha.company else 'No Company',
            'property': alpha.property.property_name if alpha.property else 'No Property',
            'id': alpha.id,
            'created': alpha.CreatedTs.strftime('%Y-%m-%d')
        })
    
    return JsonResponse({
        'exists': len(customers) > 0,
        'customers': customers,
        'count': len(customers)
    })

@csrf_exempt
def get_properties_by_company(request):
    """Get properties for a company with reservation status"""
    tenant = getattr(request, 'tenant', None)
    if not is_superuser_request(request) and tenant:
        company_id = tenant.id
    else:
        company_id = request.GET.get('company_id')
    customer_mobile = request.GET.get('customer_mobile', '')
    
    if not company_id:
        return JsonResponse({'properties': []})
    
    try:
        # Get properties for the company
        properties = Property.objects.filter(
            company_id=company_id,
            IsActive=True
        ).select_related('reserved_for').order_by('property_name')
        
        # Get existing AlphaData for this customer (if editing)
        existing_customer = None
        if customer_mobile:
            existing_customer = AlphaData.objects.filter(
                customer_mobile=customer_mobile,
                IsActive=True
            ).first()
        
        properties_list = []
        for prop in properties:
            # Determine availability
            is_available = False
            is_reserved_for_this_customer = False
            
            if prop.availability_status == 'available':
                is_available = True
            elif prop.availability_status == 'reserved':
                if existing_customer and prop.reserved_for == existing_customer:
                    is_available = True
                    is_reserved_for_this_customer = True
            elif prop.availability_status in ['sold', 'rented']:
                is_available = False
            
            properties_list.append({
                'id': prop.id,
                'property_code': prop.property_code,
                'property_name': prop.property_name,
                'unit_type': prop.get_unit_type_display(),
                'availability_status': prop.availability_status,
                'status_display': prop.get_availability_status_display(),
                'price': float(prop.price) if prop.price else 0,
                'price_text': f"₹{prop.price:,.2f}" if prop.price else "Not set",
                'area': f"{prop.super_builtup_area or 0} {prop.area_unit}" if prop.super_builtup_area else "Not set",
                'bedrooms': prop.bedrooms,
                'bathrooms': prop.bathrooms,
                'is_available': is_available,
                'is_reserved_for_this_customer': is_reserved_for_this_customer,
                'reserved_for_name': prop.reserved_for.customer_name if prop.reserved_for else None,
                'warning_message': None if is_available else 
                    f"Property is {prop.availability_status}" + 
                    (f" for {prop.reserved_for.customer_name}" if prop.reserved_for else "")
            })
        
        return JsonResponse({
            'success': True,
            'properties': properties_list,
            'existing_customer': existing_customer.customer_name if existing_customer else None
        })
        
    except Exception as e:
        logger.error(f"Error getting properties by company: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@csrf_exempt
def get_company_properties(request):
    """AJAX endpoint to get properties for a specific company"""
    tenant = getattr(request, 'tenant', None)
    if not is_superuser_request(request) and tenant:
        company_id = tenant.id
    else:
        company_id = request.GET.get('company_id')
    
    if not company_id:
        return JsonResponse({'properties': []})
    
    # Get properties (available or reserved)
    properties = Property.objects.filter(
        company_id=company_id,
        IsActive=True
    ).exclude(
        availability_status='sold'
    ).order_by('property_code')
    
    properties_data = []
    for prop in properties:
        properties_data.append({
            'id': prop.id,
            'property_code': prop.property_code,
            'property_name': prop.property_name,
            'unit_type': prop.get_unit_type_display(),
            'availability_status': prop.availability_status,
            'price': str(prop.price) if prop.price else 'Not set',
            'area': str(prop.super_builtup_area) if prop.super_builtup_area else 'Not set'
        })
    
    return JsonResponse({'properties': properties_data})

# =======================================================================================
# Home & Basic Views
# =======================================================================================
def home(request):
    user = get_logged_in_user(request)
    if isinstance(user, (HttpResponseRedirect, HttpResponse)):
        return user
    
    return redirect('core:add_property')

def success(request, strpath, arg1=None, arg2=None, arg3=None, arg4=None, arg5=None):
    context = {"strpath": strpath}
    
    if arg1 is not None:
        context["arg1"] = arg1
    if arg2 is not None:
        context["arg2"] = arg2
    if arg3 is not None:
        context["arg3"] = arg3
    if arg4 is not None:
        context["arg4"] = arg4
    if arg5 is not None:
        context["arg5"] = arg5
    
    return render(request, "core/success.html", context)

# =======================================================================================
# Topic Views
# =======================================================================================
def topic(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    Topics = Topic.objects.all()
    context = {"Topics": Topics, "user": user}
    return render(request, "core/topic.html", context)

def topic_add(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == "POST":
        form = TopicForm(request.POST or None)
        if form.is_valid():
            form.save()
            return redirect(reverse("core:success", args=["core:topic"]))
    else:
        form = TopicForm()

    context = {"form": form, "CRUD": "Add", "user": user}
    return render(request, "core/topic_form.html", context)

def topic_edit(request, TopicId):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    topic = get_object_or_404(Topic, TopicId=TopicId)

    if request.method == "POST":
        form = TopicForm(request.POST, instance=topic)
        if form.is_valid():
            form.save()
            return redirect(reverse("core:success", args=["core:topic"]))
    else:
        form = TopicForm(instance=topic)

    context = {"form": form, "CRUD": "Edit", "user": user}
    return render(request, "core/topic_form.html", context)

# =======================================================================================
# DataSource Views
# =======================================================================================
def datasource(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    DataSources = DataSource.objects.all()
    context = {"DataSources": DataSources, "user": user}
    return render(request, "core/datasource.html", context)

def datasource_add(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == "POST":
        form = DataSourceForm(request.POST or None)
        if form.is_valid():
            form.save()
            return redirect(reverse("core:success", args=["core:datasource"]))
    else:
        form = DataSourceForm()

    context = {"form": form, "CRUD": "Add", "user": user}
    return render(request, "core/datasource_form.html", context)

def datasource_edit(request, Id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    datasource = get_object_or_404(DataSource, pk=Id)

    if request.method == "POST":
        form = DataSourceForm(request.POST, instance=datasource)
        if form.is_valid():
            form.save()
            return redirect(reverse("core:success", args=["core:datasource"]))
    else:
        form = DataSourceForm(instance=datasource)

    context = {"form": form, "CRUD": "Edit", "user": user}
    return render(request, "core/datasource_form.html", context)

# =======================================================================================
# Campaign Views
# =======================================================================================
def campaign_list(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    campaigns = Campaign.objects.all()
    return render(request, 'core/campaign_list.html', {'campaigns': campaigns, 'user': user})

def campaign_add(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == "POST":
        form = CampaignForm(request.POST)
        if form.is_valid():
            campaign = form.save(commit=False)
            campaign.CreatedBy = user
            campaign.ModifiedBy = user
            campaign.save()
            return redirect(reverse("core:success", args=["core:campaign-list"]))
    else:
        form = CampaignForm()

    context = {
        "form": form,
        "CRUD": "Add",
        "user": user
    }
    return render(request, "core/campaign_form.html", context)

def campaign_edit(request, Id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    campaign = get_object_or_404(Campaign, pk=Id)

    if request.method == "POST":
        form = CampaignForm(request.POST, instance=campaign)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.ModifiedBy = user
            obj.save()
            return redirect(reverse("core:success", args=["core:campaign-list"]))
    else:
        form = CampaignForm(instance=campaign)

    context = {
        "form": form,
        "CRUD": "Edit",
        "user": user
    }
    return render(request, "core/campaign_form.html", context)

# =======================================================================================
# Import Data Views
# =======================================================================================
def clean_str(value):
    return str(value).strip() if value and not pd.isna(value) else ''

def truncate(value, max_length=255):
    return value[:max_length] if value else ''

def import_data_view(request, id=None):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    instance = get_object_or_404(ImportTrack, id=id) if id else None
    sheet_html = None
    existing_rows = None

    if request.method == 'POST':
        form = ImportTrackForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            imported_file = request.FILES.get('ImportFileName') or (instance and instance.ImportFileName)
            file_name = imported_file.name if imported_file else ''
            ext = file_name.split('.')[-1].lower()

            try:
                if ext == 'csv':
                    df = pd.read_csv(imported_file, on_bad_lines='skip')
                elif ext in ['xlsx', 'xls']:
                    df = pd.read_excel(imported_file)
                else:
                    raise ValueError("Unsupported file format. Only CSV or Excel allowed.")

                sheet_html = df.to_html(classes="table table-sm table-bordered", index=False)

                # Initialize counts
                duplicates_count = 0
                new_records_count = 0
                missing_data_count = 0
                too_long_name_count = 0

                unique_keys = set()
                new_data_rows = []

                for _, row in df.iterrows():
                    name = clean_str(row.get("full_name"))
                    email = clean_str(row.get("email"))
                    phone = clean_str(row.get("phone")).split('.')[0] if row.get("phone") else ''

                    if not name or not email or not phone:
                        missing_data_count += 1
                        continue

                    if name and len(name) > 255:
                        too_long_name_count += 1
                        name = truncate(name)

                    key = (email.lower(), phone)

                    if AlphaData.objects.filter(
                        Q(PersonEmailId__iexact=email) | Q(PersonContactNumber1=phone)
                    ).exists() or key in unique_keys:
                        duplicates_count += 1
                        continue

                    unique_keys.add(key)
                    row["full_name"] = name
                    new_data_rows.append(row)

                if not new_data_rows:
                    return render(request, 'core/error.html', {
                        'error_message': f"All records skipped. {duplicates_count} duplicates, "
                                         f"{missing_data_count} missing data, {too_long_name_count} name too long.",
                        'strpath': 'core:import_data_view',
                        'arg1': None, 'arg2': None, 'arg3': None, 'arg4': None, 'arg5': None,
                        'user': user
                    })

                import_track = form.save(commit=False)
                if instance:
                    import_track.ModifiedBy = user
                else:
                    import_track.CreatedBy = user
                    import_track.ModifiedBy = user
                import_track.save()

                for row in new_data_rows:
                    AlphaData.objects.create(
                        Topic=import_track.Topic,
                        DataSource=import_track.DataSource,
                        Campaign=import_track.Campaign,
                        Desingnation=clean_str(row.get("Designation")),
                        CompanyName=clean_str(row.get("company_name")),
                        CompanyWebsite=clean_str(row.get("company_website")),
                        Sectors=clean_str(row.get("sectors")),
                        PersonName=truncate(clean_str(row.get("full_name"))),                        
                        PersonContactNumber1=str(clean_str(row.get("phone"))).strip().split('.')[0] if row.get("phone") else '',
                        PersonContactNumber2=str(clean_str(row.get("phone2"))).strip().split('.')[0] if row.get("phone2") else '',
                        PersonContactNumber3=str(clean_str(row.get("phone3"))).strip().split('.')[0] if row.get("phone3") else '',
                        PersonEmailId=clean_str(row.get("email")),
                        PersonEmailId2=clean_str(row.get("email2")),
                        PersonCity=clean_str(row.get("city")),
                        State=clean_str(row.get("state")),
                        Country=clean_str(row.get("country")),
                        DataGenerationTs=pd.to_datetime(row.get("created_time"), errors='coerce'),
                        ImportTrack=import_track,
                        IsActive=import_track.IsActive,                      
                        
                    )
                    new_records_count += 1

                summary_message = (
                    f"{new_records_count} new records imported successfully.<br>"
                    f"{duplicates_count} duplicates skipped.<br>"
                    f"{missing_data_count} skipped due to missing required fields.<br>"
                    f"{too_long_name_count} skipped or truncated due to overly long names."
                )

                return render(request, 'core/success.html', {
                    'message': summary_message,
                    'strpath': 'core:import_file_list',
                    'arg1': None, 'arg2': None, 'arg3': None, 'arg4': None, 'arg5': None,
                    'user': user
                })

            except Exception as e:
                form.add_error('ImportFileName', f"Error processing file: {str(e)}")

    else:
        form = ImportTrackForm(instance=instance)

        if instance and instance.ImportFileName:
            try:
                path = instance.ImportFileName.path
                if path.lower().endswith('.csv'):
                    df = pd.read_csv(path, on_bad_lines='skip')
                else:
                    df = pd.read_excel(path)
                sheet_html = df.to_html(classes="table table-sm table-bordered", index=False)
            except Exception:
                sheet_html = "<p class='text-danger'>Unable to preview file contents.</p>"

            existing_rows = AlphaData.objects.filter(ImportTrack=instance)

    return render(request, 'core/facebook_form.html', {
        'form': form,
        'user': user,
        'sheet_html': sheet_html,
        'existing_rows': existing_rows
    })

def import_file_list(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    import_files = ImportTrack.objects.all().order_by('-CreatedTs')
    return render(request, 'core/facebook_leadsheet.html', {
        'import_files': import_files, 'user': user
    })

# =======================================================================================
# Authentication Views
# =======================================================================================
@csrf_exempt
def login_user(request):
    if request.method == 'GET' and request.session.get('user_email'):
        if request.session.get('is_customer'):
            return redirect('core:portal_home')
        return redirect('core:home')

    if request.method == 'POST':
        email = (request.POST.get('email') or '').strip()
        raw_password = (request.POST.get('password') or '').strip()

        if not email or not raw_password:
            return render(request, 'core/login.html', {'error': 'Email and password are required'})

        hashed_password = hashlib.sha256(raw_password.encode('utf-8')).hexdigest()

        # 1. Try Staff/UserMaster Login (case-insensitive email)
        user = UserMaster.objects.filter(Email__iexact=email, IsActive=True).first()
        if user:
            stored_pwd = (user.Password or '').strip()
            if stored_pwd == raw_password or stored_pwd == hashed_password:
                request.session['user_id'] = user.id
                request.session['user_name'] = user.UserName
                request.session['user_email'] = user.Email
                request.session['user_role'] = user.UserRole.RoleTitle.lower() if user.UserRole else ''
                request.session['is_customer'] = False

                request.session['user_permissions'] = {
                    'CanAccessSalesExecutive': user.UserRole.CanAccessSalesExecutive if user.UserRole else False,
                    "CanAccessCore": user.UserRole.CanAccessCore if user.UserRole else False,
                    "CanAccessMaster": user.UserRole.CanAccessMaster if user.UserRole else False,
                    "CanAccessRoleModule": user.UserRole.CanAccessRoleModule if user.UserRole else False,
                    "CanAccessUserModule": user.UserRole.CanAccessUserModule if user.UserRole else False,
                    "CanAccessAssignment": user.UserRole.CanAccessAssignment if user.UserRole else False,
                    "CanAccessMonitor": user.UserRole.CanAccessMonitor if user.UserRole else False
                }

                # Default CRM Route redirects to Add Property interface
                return redirect('core:home')

        # 2. Try Customer Login (case-insensitive email)
        from .models import Customer
        customers = Customer.objects.filter(customer_email__iexact=email, IsActive=True)
        for customer in customers:
            if customer.check_password(raw_password):
                request.session['user_id'] = customer.id
                request.session['user_name'] = customer.customer_name or 'Customer'
                request.session['user_email'] = customer.customer_email
                request.session['user_role'] = 'customer'
                request.session['is_customer'] = True
                request.session['user_permissions'] = {
                    'CanAccessSalesExecutive': False,
                    "CanAccessCore": False,
                    "CanAccessMaster": False,
                    "CanAccessRoleModule": False,
                    "CanAccessUserModule": False,
                    "CanAccessAssignment": False,
                    "CanAccessMonitor": False
                }
                return redirect('core:portal_home')

        # If user or customer exists by email but password did not match
        if user or customers.exists():
            return render(request, 'core/login.html', {'error': 'Invalid password'})

        return render(request, 'core/login.html', {'error': 'Invalid email or password'})

    return render(request, 'core/login.html')

    return render(request, 'core/login.html')

def password_reset_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = UserMaster.objects.get(Email=email)
            # Decode the hex-encoded password back to string
            try:
                real_password = bytes.fromhex(user.Password).decode('utf-8')
            except ValueError:
                real_password = user.Password  # Fallback if not actually hex

            # Send the real password in the email
            send_mail(
                subject='Your Password Recovery',
                message=f'Your current password is: {real_password}',
                from_email='mayurthorve6@gmail.com',
                recipient_list=[email],
                fail_silently=False,
            )

            messages.success(request, 'Your password has been sent to your email address.')
        except UserMaster.DoesNotExist:
            messages.error(request, 'No account found with that email.')

    return render(request, 'core/password_reset.html')

def logout_view(request):
    logout(request)
    request.session.flush()
    return render(request, 'core/logout.html')

# =======================================================================================
# Assignment and Attend Views
# =======================================================================================
def my_assignments(request):
    """View for sales executive to see their assigned leads"""
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Define status categories
    STATUS_CATEGORIES = {
        'new_lead': ['No Status'],
        'in_process': [
            'Assignment', 'PendingFirstAttend', 'Pitch', 'Pitch-Rejected',
            'Proposal', 'Proposal-Rejected', 'U/Considaration', 'U/Considaration-Rejected',
            'In-Process', 'Negotiation', 'Generation', 'Whatsapp Done', 'Mail Done'
        ],
        'confirmed': [
            'Deal', 'Deal-Rejected', 'PaymentReceived', 'NotReceived', 'Terminated'
        ],
        'not_interested': [
            'Call Not Received', 'Call Later', 'Not Interested'
        ]
    }
    
    # Base queryset for AlphaData
    assigned_data = AlphaData.objects.filter(
        InsertedBy=user,
        IsActive=True
    ).select_related(
        'DataSource', 'company', 'property'
    ).prefetch_related(
        'assignment_set', 'assignment_set__attend', 
        'assignment_set__attend__Status', 'assignment_set__attend__ConfirmSubStatus'
    ).order_by('-assignment__assign_ts')

    # Get filter parameters
    status_filter = request.GET.get('status')
    status_category = request.GET.get('category')
    data_source_filter = request.GET.get('data_source')
    property_filter = request.GET.get('property')
    company_filter = request.GET.get('company')
    show_new_leads = request.GET.get('new_leads') == 'true'

    # Apply filters
    if data_source_filter:
        assigned_data = assigned_data.filter(DataSource__DataSourceName=data_source_filter)
    
    if property_filter:
        assigned_data = assigned_data.filter(property__property_name__icontains=property_filter)
    
    if company_filter:
        assigned_data = assigned_data.filter(company__CompanyName__icontains=company_filter)

    # Status category filter
    if status_category in STATUS_CATEGORIES:
        statuses = STATUS_CATEGORIES[status_category]
        assigned_data = assigned_data.filter(
            assignment__attend__Status__Status__in=statuses
        ).distinct()
    
    # Individual status filter
    elif status_filter:
        if status_filter == 'No Status':
            assigned_data = assigned_data.filter(
                Q(assignment__attend__isnull=True) | 
                Q(assignment__attend__Status__isnull=True)
            ).distinct()
        elif status_filter == 'Attempt':
            assigned_data = assigned_data.filter(
                assignment__attend__isnull=False,
                assignment__attend__Status__isnull=False
            ).distinct()
        else:
            assigned_data = assigned_data.filter(
                assignment__attend__Status__Status=status_filter
            ).distinct()

    # Show new leads only (last 24 hours)
    if show_new_leads:
        assigned_data = assigned_data.filter(
            CreatedTs__gte=timezone.now() - timedelta(hours=24)
        )

    # Calculate counts for different categories
    total_leads = assigned_data.count()
    
    # No Status count
    no_status_count = assigned_data.filter(
        Q(assignment__attend__isnull=True) | 
        Q(assignment__attend__Status__isnull=True)
    ).distinct().count()
    
    # Attempt count (any status except No Status)
    attempt_count = total_leads - no_status_count
    
    # Count by status categories
    status_categories_count = {
        'new_lead': assigned_data.filter(
            Q(assignment__attend__isnull=True) | 
            Q(assignment__attend__Status__isnull=True)
        ).distinct().count(),
        'in_process': assigned_data.filter(
            assignment__attend__Status__Status__in=STATUS_CATEGORIES['in_process']
        ).distinct().count(),
        'confirmed': assigned_data.filter(
            assignment__attend__Status__Status__in=STATUS_CATEGORIES['confirmed']
        ).distinct().count(),
        'not_interested': assigned_data.filter(
            assignment__attend__Status__Status__in=STATUS_CATEGORIES['not_interested']
        ).distinct().count(),
    }
    
    # Individual status counts for all statuses
    all_statuses = []
    for category, status_list in STATUS_CATEGORIES.items():
        all_statuses.extend(status_list)
    
    # Get all unique statuses from the database
    status_counts_query = assigned_data.exclude(
        assignment__attend__Status__isnull=True
    ).values(
        'assignment__attend__Status__Status'
    ).annotate(
        count=Count('id')
    ).order_by('assignment__attend__Status__Status')
    
    # Create a dictionary of status counts
    status_counts = {}
    for item in status_counts_query:
        status_counts[item['assignment__attend__Status__Status']] = item['count']
    
    # Add zero counts for statuses not present
    for status in all_statuses:
        if status not in status_counts:
            status_counts[status] = 0

    # Calculate specific counts
    confirm_count = status_counts.get('Deal', 0)
    interested_count = assigned_data.filter(
        assignment__attend__Status__Status='In-Process'
    ).distinct().count()
    
    # New leads count (created in last 24 hours)
    new_leads_count = AlphaData.objects.filter(
        InsertedBy=user,
        IsActive=True,
        CreatedTs__gte=timezone.now() - timedelta(hours=24)
    ).count()
    
    # Data source counts
    data_source_counts = assigned_data.exclude(DataSource__isnull=True).values(
        'DataSource__DataSourceName'
    ).annotate(
        total_leads=Count('id')
    ).order_by('-total_leads')

    # Property counts
    property_counts = assigned_data.exclude(property__isnull=True).values(
        'property__property_name'
    ).annotate(
        total_leads=Count('id')
    ).order_by('-total_leads')[:10]

    # Company counts
    company_counts = assigned_data.exclude(company__isnull=True).values(
        'company__CompanyName'
    ).annotate(
        total_leads=Count('id')
    ).order_by('-total_leads')[:10]

    # Get latest attend information
    latest_attend = Attend.objects.filter(
        Assignment__alpha_data=OuterRef('pk')
    ).order_by('-AttendDateTime')

    assigned_data = assigned_data.annotate(
        latest_status_text=Subquery(latest_attend.values('Status__Status')[:1]),
        latest_confirm_value=Subquery(latest_attend.values('ConfirmValue')[:1]),
        latest_sub_status=Subquery(latest_attend.values('ConfirmSubStatus__SubStatus')[:1]),
        latest_interested_sub_status=Subquery(latest_attend.values('InterestedSubStatus__SubStatus')[:1]),
        latest_reminder_date=Subquery(latest_attend.values('ReminderDate')[:1]),  # NEW
        assignment_ts=Subquery(
            Assignment.objects.filter(
                alpha_data=OuterRef('pk')
            ).order_by('-assign_ts').values('assign_ts')[:1]
        )
    )

    # Total confirm value (only for Deal status)
    total_confirm_value = assigned_data.filter(
        assignment__attend__Status__Status='Deal'
    ).aggregate(
        total_confirm=Sum('assignment__attend__ConfirmValue')
    )['total_confirm'] or 0
    
    # New assignments count (last 5 hours)
    new_assignments_count = assigned_data.filter(
        assignment_ts__gte=timezone.now() - timedelta(hours=5)
    ).count()
    
    # Get the actual data
    alpha_data_list = list(assigned_data)
    
    # Calculate total lead value (sum of all ConfirmValue)
    total_leadvalue = assigned_data.aggregate(
        total_lead=Sum('assignment__attend__ConfirmValue')
    )['total_lead'] or 0
    
    context = {
        'total_confirm_value': total_confirm_value,
        'total_leadvalue': total_leadvalue,
        'new_leads_count': new_leads_count,
        'new_assignments_count': new_assignments_count,
        'user': user,
        'status_counts': status_counts,
        'status_categories_count': status_categories_count,
        'alpha_data': alpha_data_list,
        'active_status': status_filter,
        'active_category': status_category,
        'show_new_leads': show_new_leads,
        'interested_count': interested_count,
        'total_leads': total_leads,
        'no_status_count': no_status_count,
        'attempt_count': attempt_count,
        'confirm_count': confirm_count,
        'data_source_counts': data_source_counts,
        'property_counts': property_counts,
        'company_counts': company_counts,
        'active_data_source': data_source_filter,
        'active_property': property_filter,
        'active_company': company_filter,
        'STATUS_CATEGORIES': STATUS_CATEGORIES,
        'now': timezone.now(),
    }
    
    return render(request, 'core/my_assignments.html', context)

def assignment_detail(request, alpha_id):
    """
    View customer assignment details with property management
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Get AlphaData with all related data
    try:
        alpha = AlphaData.objects.select_related(
            'company', 'property', 'DataSource'
        ).prefetch_related(
            'assignment_set',
            'assignment_set__attend',
            'assignment_set__attend__Status',
            'assignment_set__attend__ConfirmSubStatus'
        ).get(id=alpha_id)
    except AlphaData.DoesNotExist:
        messages.error(request, f"Customer with ID {alpha_id} not found.")
        return redirect('core:my_assignments')
    
    # =============================================
    # AJAX REQUESTS HANDLING (MUST BE BEFORE POST)
    # =============================================
    if request.GET.get('get_properties') == '1':
        company_id = request.GET.get('company_id')
        if company_id:
            try:
                # Get properties for the selected company
                properties = Property.objects.filter(
                    company_id=company_id,
                    IsActive=True
                ).select_related('reserved_for').order_by('property_name')
                
                properties_list = []
                for prop in properties:
                    # Check if property is available for this customer
                    is_reserved_for_current = prop.reserved_for == alpha if prop.reserved_for else False
                    is_available = False
                    
                    if prop.availability_status == 'available':
                        is_available = True
                    elif prop.availability_status == 'reserved' and is_reserved_for_current:
                        is_available = True
                    elif prop.availability_status == 'reserved' and not is_reserved_for_current:
                        is_available = False
                    else:
                        is_available = False
                    
                    properties_list.append({
                        'id': prop.id,
                        'name': prop.property_name,
                        'code': prop.property_code or '',
                        'unit_type': prop.get_unit_type_display(),
                        'floor_number': prop.floor_number,
                        'price': float(prop.price) if prop.price else 0,
                        'price_text': f"₹{prop.price:,.2f}" if prop.price else "Not set",
                        'area': f"{prop.super_builtup_area or 0} {prop.area_unit}" if prop.super_builtup_area else "Not set",
                        'bedrooms': prop.bedrooms,
                        'bathrooms': prop.bathrooms,
                        'status': prop.availability_status,
                        'availability_text': prop.get_availability_status_display(),
                        'is_available': is_available,
                        'is_reserved_for_current': is_reserved_for_current,
                        'reserved_for_name': prop.reserved_for.customer_name if prop.reserved_for else None,
                    })
                
                return JsonResponse({
                    'success': True,
                    'properties': properties_list
                })
            except Exception as e:
                logger.error(f"Error getting properties: {e}")
                return JsonResponse({
                    'success': False,
                    'error': str(e)
                })
        return JsonResponse({'success': False, 'error': 'Company ID required'})
    
    # Get or create assignment
    try:
        assignment, created = Assignment.objects.get_or_create(
            alpha_data=alpha,
            defaults={
                'assign_to': user,
                'assign_by': user,
                'remark': 'Auto-created assignment',
                'is_active': True
            }
        )
    except Exception as e:
        assignment = None
        messages.error(request, f"Error with assignment: {str(e)}")
        logger.error(f"Error creating assignment: {e}")
    
    # Get latest attend record
    latest_attend = None
    if assignment:
        try:
            latest_attend = Attend.objects.filter(Assignment=assignment).order_by('-AttendDateTime').first()
        except Exception as e:
            logger.error(f"Error getting latest attend: {e}")
            latest_attend = None
    
    # Initialize forms
    attend_form = AttendForm(request.POST or None,  prefix='attend')
    customer_form = CustomerUpdateForm(request.POST or None, instance=alpha, prefix='id')
    
    # Handle POST requests
    if request.method == 'POST':
        logger.debug(f"POST request for alpha_id={alpha_id}")
        
        # =============================================
        # 1. UPDATE STATUS
        # =============================================
        if 'update_status' in request.POST and attend_form.is_valid():
            try:
                with transaction.atomic():
                    attend = attend_form.save(commit=False)
                    attend.Assignment = assignment
                    attend.AttendBy = user
                    attend.AttendDateTime = timezone.now()
                    attend.save()
                    
                    # Create history record
                    AttendHistory.objects.create(
                        Attend=attend,
                        History=f"Status updated to {attend.Status.Status if attend.Status else 'None'} by {user.UserName}",
                        Timestamp=timezone.now()
                    )
                    
                    messages.success(request, "✅ Status updated successfully!")
                    return redirect('core:assignment_detail', alpha_id=alpha_id)
            except Exception as e:
                logger.error(f"Error updating status: {e}")
                messages.error(request, f"❌ Error updating status: {str(e)}")
        
        # =============================================
        # 2. UPDATE CUSTOMER INFO
        # =============================================
        elif 'update_customer' in request.POST and customer_form.is_valid():
            print("========== UPDATE CUSTOMER DEBUG ==========")
            print("POST DATA:", dict(request.POST))      
            logger.info("POST DATA:", dict(request.POST))            
            '''
            try:
                with transaction.atomic():
                    # 1. Update AlphaData
                    alpha = customer_form.save(commit=False)
                    alpha.ModifiedBy = user
                    alpha.save()

                    # 2. Sync to DirectEnquiry (ALL matching enquiries)
                    updated =DirectEnquiry.objects.filter(
                        customer_mobile=alpha.customer_mobile
                    ).update(
                        customer_email=alpha.customer_email,
                        customer_name=alpha.customer_name,
                        customer_budget=alpha.customer_budget,
                        preference=alpha.customer_preference,
                        other_preference=alpha.preference_other,
                        remarks=alpha.customer_remarks,
                        ModifiedBy=user
                    )

                    logger.info(f"Updated {updated} DirectEnquiry rows")
                    messages.success(
                        request,
                        "✅ Customer information updated and synced with enquiries!"
                    )
                    return redirect('core:assignment_detail', alpha_id=alpha_id)

            except Exception as e:
                logger.error(f"Error updating customer & enquiry: {e}")
                messages.error(
                    request,
                    f"❌ Error updating customer details: {str(e)}"
                )
            '''
        # =============================================
        # 3. ASSIGN COMPANY
        # =============================================
        elif 'assign_company' in request.POST:
            company_id = request.POST.get('company_id')
            if company_id:
                try:
                    with transaction.atomic():
                        company = Company.objects.get(id=company_id, IsActive=True)
                        alpha.company = company
                        alpha.ModifiedBy = user
                        alpha.save()
                        
                        messages.success(request, f"✅ Company '{company.CompanyName}' assigned successfully!")
                        return redirect('core:assignment_detail', alpha_id=alpha_id)
                except Company.DoesNotExist:
                    messages.error(request, "❌ Company not found!")
                except Exception as e:
                    logger.error(f"Error assigning company: {e}")
                    messages.error(request, f"❌ Error assigning company: {str(e)}")
            else:
                messages.error(request, "❌ Please select a company!")
        
        # =============================================
        # 4. ASSIGN PROPERTY
        # =============================================
        elif 'assign_property' in request.POST:
            property_id = request.POST.get('property_id')
            if property_id:
                try:
                    with transaction.atomic():
                        # Get the property
                        property_obj = Property.objects.get(id=property_id, IsActive=True)
                        
                        # Check if property belongs to the assigned company
                        if alpha.company and property_obj.company != alpha.company:
                            messages.error(request, "❌ Selected property does not belong to the assigned company!")
                            return redirect('core:assignment_detail', alpha_id=alpha_id)
                        
                        # Check if property is already reserved for another customer
                        if property_obj.availability_status == 'reserved' and property_obj.reserved_for:
                            if property_obj.reserved_for != alpha:
                                messages.error(request, f"❌ Property is already reserved for {property_obj.reserved_for.customer_name}")
                                return redirect('core:assignment_detail', alpha_id=alpha_id)
                        
                        # Check if property is sold/rented
                        if property_obj.availability_status in ['sold', 'rented']:
                            messages.error(request, f"❌ Property is already {property_obj.availability_status}")
                            return redirect('core:assignment_detail', alpha_id=alpha_id)
                        
                        # Reserve property for this customer
                        property_obj.availability_status = 'reserved'
                        property_obj.reserved_for = alpha
                        property_obj.reserved_by = user
                        property_obj.reserved_until = timezone.now() + timedelta(days=7)
                        property_obj.save()
                        
                        # Assign property to customer
                        alpha.property = property_obj
                        alpha.ModifiedBy = user
                        alpha.save()
                        
                        # Update assignment remark
                        if assignment:
                            assignment.remark = f"Property '{property_obj.property_name}' assigned on {timezone.now().strftime('%Y-%m-%d')}"
                            assignment.save()
                        
                        messages.success(request, f"✅ Property '{property_obj.property_name}' assigned successfully! Reserved until {property_obj.reserved_until.strftime('%d %b %Y')}")
                        return redirect('core:assignment_detail', alpha_id=alpha_id)
                except Property.DoesNotExist:
                    messages.error(request, "❌ Property not found!")
                except Exception as e:
                    logger.error(f"Error assigning property: {e}")
                    messages.error(request, f"❌ Error assigning property: {str(e)}")
            else:
                messages.error(request, "❌ Please select a property!")
        
        # =============================================
        # 5. RELEASE PROPERTY
        # =============================================
        elif 'release_property' in request.POST:
            if alpha.property:
                try:
                    with transaction.atomic():
                        # Release the property reservation
                        property_obj = alpha.property
                        property_name = property_obj.property_name
                        
                        property_obj.availability_status = 'available'
                        property_obj.reserved_for = None
                        property_obj.reserved_by = None
                        property_obj.reserved_until = None
                        property_obj.save()
                        
                        # Remove property from customer
                        alpha.property = None
                        alpha.ModifiedBy = user
                        alpha.save()
                        
                        messages.success(request, f"✅ Property '{property_name}' released successfully!")
                        return redirect('core:assignment_detail', alpha_id=alpha_id)
                except Exception as e:
                    logger.error(f"Error releasing property: {e}")
                    messages.error(request, f"❌ Error releasing property: {str(e)}")
            else:
                messages.error(request, "❌ No property assigned to release!")
        
        # =============================================
        # 6. EXTEND RESERVATION
        # =============================================
        elif 'extend_reservation' in request.POST:
            if alpha.property and alpha.property.reserved_for == alpha:
                try:
                    extend_days = int(request.POST.get('extend_days', 7))
                    
                    with transaction.atomic():
                        property_obj = alpha.property
                        if not property_obj.reserved_until:
                            property_obj.reserved_until = timezone.now()
                        
                        property_obj.reserved_until = property_obj.reserved_until + timedelta(days=extend_days)
                        property_obj.save()
                        
                        messages.success(request, f"✅ Reservation extended until {property_obj.reserved_until.strftime('%d %b %Y')}")
                        return redirect('core:assignment_detail', alpha_id=alpha_id)
                except Exception as e:
                    logger.error(f"Error extending reservation: {e}")
                    messages.error(request, f"❌ Error extending reservation: {str(e)}")
            else:
                messages.error(request, "❌ No active reservation to extend!")
    
    # Get attend history
    attends = []
    if assignment:
        try:
            attends = AttendHistory.objects.filter(
                Attend__Assignment=assignment
            ).order_by('-Timestamp')[:20]
        except Exception as e:
            logger.error(f"Error getting attend history: {e}")
            attends = []
    
    # Get available companies for dropdown
    available_companies = Company.objects.filter(IsActive=True).order_by('CompanyName')
    
    # Get properties for assigned company (for direct display)
    company_properties = []
    if alpha.company:
        company_properties = Property.objects.filter(
            company=alpha.company,
            IsActive=True
        ).order_by('property_name')
    
    # Prepare context
    context = {
        'alpha': alpha,
        'user': user,
        'assignment': assignment,
        'attend_form': attend_form,
        'customer_form': customer_form,
        'last_attend': latest_attend,
        'attends': attends,
        'available_companies': available_companies,
        'company_properties': company_properties,
        'has_property': alpha.property is not None,
        'has_company': alpha.company is not None,
        'now': timezone.now(),
    }
    
    return render(request, 'core/assignment_detail.html', context)

# =======================================================================================
# Customer Creation Views
# =======================================================================================
@require_http_methods(["GET", "POST"])
def create_customer_company_property(request):
    """
    Create customer with company and property in single form
    Automatically assigns to current logged-in sales executive
    Prevents duplicate entries
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Check if user is active
    if not user.IsActive:
        messages.error(request, "Your account is inactive. Please contact administrator.")
        request.session.flush()
        return redirect('core:login')
    
    # Check if user has sales executive access
    if user.UserRole and not user.UserRole.CanAccessSalesExecutive:
        messages.error(request, "You don't have permission to access this module.")
        return redirect('core:home')
    
    if request.method == 'POST':
        form = CustomerCompanyPropertyForm(request.POST)
        
        if form.is_valid():
            try:
                # Use transaction to ensure atomicity
                with transaction.atomic():
                    # SECTION 1: Handle Company with duplicate check
                    company_choice = form.cleaned_data['company_choice']
                    
                    if company_choice == 'existing':
                        company = form.cleaned_data['existing_company']
                    else:
                        # Check for duplicate company name again (race condition)
                        new_company_name = form.cleaned_data['new_company_name'].strip()
                        if Company.objects.filter(
                            CompanyName__iexact=new_company_name,
                            IsActive=True
                        ).exists():
                            messages.error(request, 
                                f"A company with name '{new_company_name}' already exists.")
                            return render(request, 'core/create_customer_company_property.html', {
                                'form': form,
                                'user': user
                            })
                        
                        # Create new company
                        company = Company.objects.create(
                            CompanyName=new_company_name,
                            CompanyWebsite=form.cleaned_data.get('new_company_website'),
                            CompanySector=form.cleaned_data.get('new_company_sector'),
                            IsActive=True,
                            CreatedBy=user,
                            ModifiedBy=user
                        )
                    
                    # SECTION 2: Check for duplicate customer (race condition)
                    customer_mobile = form.cleaned_data['customer_mobile']
                    customer_email = form.cleaned_data.get('customer_email')
                    
                    # Check by mobile (primary check)
                    if AlphaData.objects.filter(
                        customer_mobile=customer_mobile,
                        IsActive=True
                    ).exists():
                        messages.error(request, 
                            f"A customer with mobile number '{customer_mobile}' already exists.")
                        return render(request, 'core/create_customer_company_property.html', {
                            'form': form,
                            'user': user
                        })
                    
                    # Check by email if provided
                    if customer_email and AlphaData.objects.filter(
                        customer_email__iexact=customer_email,
                        IsActive=True
                    ).exists():
                        messages.error(request, 
                            f"A customer with email '{customer_email}' already exists.")
                        return render(request, 'core/create_customer_company_property.html', {
                            'form': form,
                            'user': user
                        })
                    
                    # Create customer (AlphaData)
                    customer = AlphaData.objects.create(
                        DataSource=form.cleaned_data['data_source'],
                        customer_name=form.cleaned_data['customer_name'].strip(),
                        customer_email=customer_email,
                        customer_mobile=customer_mobile,
                        company=company,
                        property=None,
                        IsActive=True,
                        CreatedBy=user,
                        ModifiedBy=user,
                        InsertedBy=user
                    )
                    
                    # SECTION 3: Handle Property with duplicate check
                    property_obj = None
                    if form.cleaned_data['create_property']:
                        property_name = form.cleaned_data['property_name'].strip()
                        
                        # Check for duplicate property name
                        if Property.objects.filter(
                            company=company,
                            property_name__iexact=property_name,
                            IsActive=True
                        ).exists():
                            messages.error(request, 
                                f"A property with name '{property_name}' already exists for {company.CompanyName}.")
                            return render(request, 'core/create_customer_company_property.html', {
                                'form': form,
                                'user': user
                            })
                        
                        # Create property
                        property_obj = Property.objects.create(
                            company=company,
                            property_name=property_name,
                            property_category=form.cleaned_data['property_category'],
                            property_sub_type=form.cleaned_data['property_sub_type'],
                            transaction_type=form.cleaned_data['transaction_type'],
                            unit_type=form.cleaned_data['unit_type'],
                            price=form.cleaned_data['price'],
                            super_builtup_area=form.cleaned_data.get('super_builtup_area'),
                            builtup_area=None,
                            carpet_area=None,
                            area_unit=form.cleaned_data['area_unit'],
                            bedrooms=form.cleaned_data['bedrooms'],
                            bathrooms=form.cleaned_data['bathrooms'],
                            floor_number=1,
                            balconies=1,
                            car_parking=1,
                            furnishing_status='unfurnished',
                            availability_status=form.cleaned_data['availability_status'],
                            sales_status='open',
                            price_negotiable=False,
                            crm_visibility=True,
                            reserved_for=customer,
                            reserved_by=user,
                            reserved_until=timezone.now() + timedelta(days=7),
                            IsActive=True,
                            CreatedBy=user,
                            ModifiedBy=user
                        )
                        
                        # Auto-calculate price per sqft
                        if property_obj.price and property_obj.super_builtup_area:
                            try:
                                property_obj.price_per_sqft = property_obj.price / property_obj.super_builtup_area
                                property_obj.save()
                            except:
                                pass
                        
                        # Update customer with property
                        customer.property = property_obj
                        customer.save()
                    
                    # SECTION 4: Create Assignment - AUTO-ASSIGN TO CURRENT USER
                    assignment = Assignment.objects.create(
                        alpha_data=customer,
                        assign_to=user,
                        assign_by=user,
                        remark=form.cleaned_data.get('remarks', ''),
                        is_active=True
                    )
                    
                    # SECTION 5: Create initial status
                    initial_status = StatusMaster.objects.filter(Status='New Lead').first()
                    if not initial_status:
                        initial_status = StatusMaster.objects.create(
                            Status='New Lead',
                            IsActive=True,
                            CreatedBy=user,
                            ModifiedBy=user
                        )
                    
                    # Create attend record
                    Attend.objects.create(
                        Assignment=assignment,
                        AttendDateTime=timezone.now(),
                        Status=initial_status,
                        StatusRemark='Lead created through combined form',
                        AttendBy=user
                    )
                    
                    # Create assignment history
                    AssignmentHistory.objects.create(
                        Assignment=assignment,
                        History=f"""Lead created by {user.UserName} on {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}
                        Customer ID: {customer.id}
                        Customer: {customer.customer_name}
                        Mobile: {customer.customer_mobile}
                        Email: {customer.customer_email or 'Not provided'}
                        Company: {company.CompanyName} (ID: {company.id})
                        Data Source: {form.cleaned_data['data_source']}
                        Auto-assigned to: {user.UserName}
                        Remarks: {form.cleaned_data.get('remarks', 'None')}
                        Property Created: {'Yes' if property_obj else 'No'}"""
                    )
                
                # SUCCESS MESSAGE
                success_msg = f"""
                <div class='alert alert-success'>
                    <h5><i class='fas fa-check-circle'></i> Successfully Created!</h5>
                    <ul class='mb-0'>
                        <li><strong>Customer:</strong> {customer.customer_name}</li>
                        <li><strong>Mobile:</strong> {customer.customer_mobile}</li>
                        <li><strong>Company:</strong> {company.CompanyName}</li>
                        <li><strong>Assigned to:</strong> You ({user.UserName})</li>
                """
                
                if property_obj:
                    success_msg += f"""
                        <li><strong>Property:</strong> {property_obj.property_name}</li>
                        <li><strong>Price:</strong> ₹{property_obj.price:,.2f}</li>
                        <li><strong>Reserved Until:</strong> {property_obj.reserved_until.strftime('%d %b %Y')}</li>
                    """
                
                success_msg += """
                    </ul>
                </div>
                """
                
                messages.success(request, success_msg)
                
                # Clear form after successful submission
                form = CustomerCompanyPropertyForm()
                
                # Redirect to prevent form resubmission
                return redirect('create_customer_company_property')
                
            except Exception as e:
                # Log the error
                logger.error(f"Error in create_customer_company_property: {str(e)}", exc_info=True)
                
                error_msg = f"""
                <div class='alert alert-danger'>
                    <h5><i class='fas fa-exclamation-triangle'></i> Error!</h5>
                    <p class='mb-0'>Failed to create record: {str(e)}</p>
                </div>
                """
                messages.error(request, error_msg)
                return render(request, 'core/create_customer_company_property.html', {
                    'form': form,
                    'user': user
                })
    else:
        # GET request - show empty form
        form = CustomerCompanyPropertyForm()
    
    return render(request, 'core/create_customer_company_property.html', {
        'form': form,
        'user': user
    })

# =======================================================================================
# API Endpoints
# =======================================================================================
@csrf_exempt
def check_customer_mobile(request):
    """API endpoint to check if mobile number exists"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            mobile = data.get('mobile', '').strip()
            
            if not mobile:
                return JsonResponse({'exists': False, 'message': 'Mobile number required'})
            
            exists = AlphaData.objects.filter(
                customer_mobile=mobile,
                IsActive=True
            ).exists()
            
            return JsonResponse({'exists': exists, 'mobile': mobile})
            
        except Exception as e:
            logger.error(f"Error checking customer mobile: {e}")
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

@csrf_exempt
def check_customer_email(request):
    """API endpoint to check if email exists"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email', '').strip().lower()
            
            if not email:
                return JsonResponse({'exists': False, 'message': 'Email required'})
            
            exists = AlphaData.objects.filter(
                customer_email__iexact=email,
                IsActive=True
            ).exists()
            
            return JsonResponse({'exists': exists, 'email': email})
            
        except Exception as e:
            logger.error(f"Error checking customer email: {e}")
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

@csrf_exempt
def check_company_name(request):
    """API endpoint to check if company name exists"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            company_name = data.get('company_name', '').strip()
            
            if not company_name:
                return JsonResponse({'exists': False, 'message': 'Company name required'})
            
            exists = Company.objects.filter(
                CompanyName__iexact=company_name,
                IsActive=True
            ).exists()
            
            return JsonResponse({'exists': exists, 'company_name': company_name})
            
        except Exception as e:
            logger.error(f"Error checking company name: {e}")
            return JsonResponse({'error': str(e)}, status=400)
    
    return JsonResponse({'error': 'Invalid request method'}, status=405)

@csrf_exempt
def get_properties_for_company(request, alpha_id):
    """
    AJAX endpoint to get properties for a company
    """
    if not request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)
    
    company_id = request.GET.get('company_id')
    if not company_id:
        return JsonResponse({'error': 'Company ID required'}, status=400)
    
    try:
        # Get the customer
        alpha = AlphaData.objects.get(id=alpha_id)
        
        # Get properties for the company
        properties = Property.objects.filter(
            company_id=company_id,
            IsActive=True
        ).select_related('reserved_for', 'company').order_by('property_name')
        
        properties_list = []
        for prop in properties:
            # Check availability for this customer
            is_reserved_for_current = prop.reserved_for == alpha if prop.reserved_for else False
            is_available = prop.availability_status == 'available' or (prop.availability_status == 'reserved' and is_reserved_for_current)
            
            properties_list.append({
                'id': prop.id,
                'name': f"{prop.property_name} ({prop.property_code})",
                'code': prop.property_code or '',
                'unit_type': prop.get_unit_type_display(),
                'floor_number': prop.floor_number,
                'price': float(prop.price) if prop.price else 0,
                'price_text': f"₹{prop.price:,.2f}" if prop.price else "Not set",
                'area': f"{prop.super_builtup_area or 0} {prop.area_unit}" if prop.super_builtup_area else "Not set",
                'bedrooms': prop.bedrooms,
                'bathrooms': prop.bathrooms,
                'status': prop.availability_status,
                'availability_text': prop.get_availability_status_display(),
                'is_available': is_available,
                'is_reserved_for_current': is_reserved_for_current,
                'reserved_for_name': prop.reserved_for.customer_name if prop.reserved_for else None,
            })
        
        return JsonResponse({
            'success': True,
            'properties': properties_list
        })
        
    except Exception as e:
        logger.error(f"Error getting properties for company: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

# =======================================================================================
# History View
# =======================================================================================
def history_view(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # AttendHistory का data (latest first)
    attend_history = AttendHistory.objects.order_by('-Timestamp')

    # AssignmentHistory का data (latest first)
    assignment_history = AssignmentHistory.objects.select_related(
        "Assignment__assign_to", "Assignment__assign_by"
    ).all().order_by('-created_at')

    context = {
        "attend_history": attend_history,
        "assignment_history": assignment_history,
        "total_attend": attend_history.count(),
        "total_assignment": assignment_history.count(),
        "user": user,
    }
    return render(request, "core/history.html", context)

# =======================================================================================
# Role Master Views
# =======================================================================================
def role_list(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    roles = RoleMaster.objects.all()
    return render(request, 'core/rolemodule-list.html', {
        'roles': roles,
        'user': user,
    })

def add_role_master(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == 'POST':
        form = RoleMasterForm(request.POST)
        if form.is_valid():
            role = form.save(commit=False)
            role.CreatedBy = user.id
            role.ModifiedBy = user.id
            role.save()
            messages.success(request, 'Role created successfully.')
            return redirect('core:role_list')
        else:
            messages.error(request, 'Form validation failed.')
    else:
        form = RoleMasterForm()

    return render(request, 'core/rolemodule-form.html', {
        'form': form,
        'user': user,
    })

def edit_role_master(request, id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    role = get_object_or_404(RoleMaster, id=id)

    if request.method == 'POST':
        form = RoleMasterForm(request.POST, instance=role)
        if form.is_valid():
            updated_role = form.save(commit=False)
            updated_role.ModifiedBy = user.id
            updated_role.save()
            messages.success(request, 'Role updated successfully.')
            return redirect('core:role_list')
        else:
            messages.error(request, 'Form validation failed.')
    else:
        form = RoleMasterForm(instance=role)

    return render(request, 'core/rolemodule-form.html', {
        'form': form,
        'edit': True,
        'role': role,
        'user': user,
    })

# =======================================================================================
# User Master Views
# =======================================================================================
def add_user_master(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == 'POST':
        form = UserMasterForm(request.POST)
        if form.is_valid():
            try:
                user_obj = form.save(commit=False)
                raw_password = form.cleaned_data['Password']
                user_obj.Password = hex_password(raw_password)
                user_obj.CreatedBy = user.id
                user_obj.ModifiedBy = user.id
                if request.tenant:
                    user_obj.company = request.tenant
                user_obj.save()
                messages.success(request, 'User added successfully.')
                return redirect('core:user_list')
            except Exception as e:
                messages.error(request, f'Error adding user: {str(e)}')
                logger.error(f"Error adding user: {e}")
        else:
            messages.error(request, 'Form validation failed.')
    else:
        form = UserMasterForm()

    return render(request, 'core/usermaster-form.html', {
        'form': form,
        'edit_mode': False,
        'user': user
    })

def edit_user_master(request, id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    user_obj = get_object_or_404(UserMaster, id=id)
    verify_tenant_ownership(user_obj, request, company_field='company')

    if request.method == 'POST':
        form = UserMasterForm(request.POST, instance=user_obj)
        if form.is_valid():
            try:
                updated_user = form.save(commit=False)
                new_password = form.cleaned_data.get('Password')

                if new_password and hex_password(new_password) != user_obj.Password:
                    updated_user.Password = hex_password(new_password)

                updated_user.ModifiedBy = user.id
                if request.tenant:
                    updated_user.company = request.tenant
                updated_user.save()
                messages.success(request, 'User updated successfully.')
                return redirect('core:user_list')
            except Exception as e:
                messages.error(request, f'Error updating user: {str(e)}')
                logger.error(f"Error updating user: {e}")
        else:
            messages.error(request, 'Form validation failed.')
    else:
        form = UserMasterForm(instance=user_obj)

    return render(request, 'core/usermaster-form.html', {
        'form': form,
        'edit_mode': True,
        'user_obj': user_obj,
        'user': user
    })

def user_list(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    users = get_tenant_queryset(UserMaster.objects.all(), request).order_by('-CreatedTs')

    return render(request, 'core/usermaster-list.html', {
        'users': users,
        'user': user,   
    })

# =======================================================================================
# Alpha Data Views
# =======================================================================================
def alpha_data_list(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Get filter parameters
    datasource_filter = request.GET.get('datasource', '')
    campaign_filter = request.GET.get('campaign', '')
    status_filter = request.GET.get('status_filter', '')
    
    # Base queryset scoped strictly to tenant
    alpha_data_qs = get_tenant_queryset(
        AlphaData.objects.select_related(
            'DataSource', 'company', 'property', 'InsertedBy'
        ).prefetch_related(
            'assignment_set__attend__Status',
            'assignment_set__attend__ConfirmSubStatus'
        ).only(
            'id', 'customer_name', 'customer_email', 'customer_mobile',
            'company__CompanyName', 'property__property_name',
            'DataSource_id', 'DataSource__DataSourceName',
            'InsertedBy_id', 'InsertedBy__UserName',
            'CreatedTs', 'ModifiedTs'
        ), request
    )
    
    # Apply filters
    if datasource_filter:
        alpha_data_qs = alpha_data_qs.filter(DataSource_id=datasource_filter)
    
    if campaign_filter:
        # Filter through ImportTrack -> Campaign
        alpha_data_qs = alpha_data_qs.filter(
            ImportTrack__Campaign_id=campaign_filter
        )
    
    # Apply status filter
    if status_filter:
        if status_filter == 'no_status':
            alpha_data_qs = alpha_data_qs.filter(
                ~Exists(Assignment.objects.filter(
                    alpha_data=OuterRef('pk'),
                    attend__isnull=False
                ))
            )
        else:
            alpha_data_qs = alpha_data_qs.filter(
                assignment__attend__Status__Status=status_filter
            ).distinct()
    
    # Get DataSources for filter dropdown
    data_sources = DataSource.objects.filter(
        IsActive=True
    ).distinct().order_by('DataSourceName')
    
    # Get Campaigns for filter dropdown
    campaigns = Campaign.objects.filter(
        IsActive=True
    ).distinct().order_by('CampaignTitle')
    
    # Get status values for filter dropdown
    status_values = StatusMaster.objects.filter(
        IsActive=True
    ).distinct().values_list('Status', flat=True)
    
    # Paginate results
    paginator = Paginator(alpha_data_qs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'data_sources': data_sources,
        'campaigns': campaigns,
        'status_values': status_values,
        'page_obj': page_obj,
        'selected_datasource': datasource_filter,
        'selected_campaign': campaign_filter,
        'selected_status': status_filter,
        'user': user,
    }
    
    return render(request, 'core/alpha_data_list.html', context)

def alpha_edit(request, pk):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    record = get_object_or_404(AlphaData, pk=pk)
    if request.method == "POST":
        form = AlphaDataForm1(request.POST, instance=record)
        if form.is_valid():
            form.save()
            messages.success(request, "Record updated successfully.")
            return redirect('core:alpha_data_list')
    else:
        form = AlphaDataForm1(instance=record)

    return render(request, "core/alpha_edit.html", {"form": form, "user": user})

def alphadatalist(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Get AlphaData records scoped to tenant
    alpha_data_list = get_tenant_queryset(
        AlphaData.objects.filter(IsActive=True).select_related(
            'Topic', 'DataSource', 'Campaign', 'SourceCompany', 'SourcePerson', 'company', 'property'
        ), request
    ).order_by('-CreatedTs')
    
    # Filter functionality
    search_query = request.GET.get('search', '')
    topic_filter = request.GET.get('topic', '')
    campaign_filter = request.GET.get('campaign', '')
    city_filter = request.GET.get('city', '')
    state_filter = request.GET.get('state', '')
    country_filter = request.GET.get('country', '')
    sector_filter = request.GET.get('sector', '')
    designation_filter = request.GET.get('designation', '')
    
    if search_query:
        alpha_data_list = alpha_data_list.filter(
            Q(CompanyName__icontains=search_query) |
            Q(PersonName__icontains=search_query) |
            Q(PersonEmailId__icontains=search_query) |
            Q(Desingnation__icontains=search_query) |
            Q(Sectors__icontains=search_query)
        )
    
    if topic_filter:
        alpha_data_list = alpha_data_list.filter(Topic_id=topic_filter)
    
    if campaign_filter:
        alpha_data_list = alpha_data_list.filter(Campaign_id=campaign_filter)
    
    if city_filter:
        alpha_data_list = alpha_data_list.filter(PersonCity__icontains=city_filter)
    
    if state_filter:
        alpha_data_list = alpha_data_list.filter(State__icontains=state_filter)
    
    if country_filter:
        alpha_data_list = alpha_data_list.filter(Country__icontains=country_filter)
    
    if sector_filter:
        alpha_data_list = alpha_data_list.filter(Sectors__icontains=sector_filter)
    
    if designation_filter:
        alpha_data_list = alpha_data_list.filter(Desingnation__icontains=designation_filter)
    
    # Pagination
    paginator = Paginator(alpha_data_list, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    topics = Topic.objects.all()
    campaigns = Campaign.objects.all()
    
    # Get distinct values for the new filters scoped to tenant
    cities = alpha_data_list.exclude(PersonCity__isnull=True).exclude(PersonCity__exact='').values_list('PersonCity', flat=True).distinct().order_by('PersonCity')
    states = alpha_data_list.exclude(State__isnull=True).exclude(State__exact='').values_list('State', flat=True).distinct().order_by('State')
    countries = alpha_data_list.exclude(Country__isnull=True).exclude(Country__exact='').values_list('Country', flat=True).distinct().order_by('Country')
    sectors = alpha_data_list.exclude(Sectors__isnull=True).exclude(Sectors__exact='').values_list('Sectors', flat=True).distinct().order_by('Sectors')
    designations = alpha_data_list.exclude(Desingnation__isnull=True).exclude(Desingnation__exact='').values_list('Desingnation', flat=True).distinct().order_by('Desingnation')
    
    context = {
        'page_obj': page_obj,
        'topics': topics,
        'campaigns': campaigns,
        'cities': cities,
        'states': states,
        'countries': countries,
        'sectors': sectors,
        'designations': designations,
        'search_query': search_query,
        'selected_topic': topic_filter,
        'selected_campaign': campaign_filter,
        'selected_city': city_filter,
        'selected_state': state_filter,
        'selected_country': country_filter,
        'selected_sector': sector_filter,
        'selected_designation': designation_filter,
        'user': user,
    }
    
    return render(request, 'core/alphadatalist.html', context)

def auto_assign_to_sales_executives(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Get Sales Executive role
    sales_executive_role = RoleMaster.objects.filter(RoleTitle="Sales").first()
    if not sales_executive_role:
        messages.error(request, "Sales Executive role not found.")
        return redirect('core:alpha_data_list')

    # Get all active Sales Executive users
    sales_users = list(UserMaster.objects.filter(UserRole=sales_executive_role, IsActive=True))
    if not sales_users:
        messages.warning(request, "No active Sales Executives found.")
        return redirect('core:alpha_data_list')

    # Optional campaign filter
    campaign_id = request.GET.get('campaign')
    unassigned_data = AlphaData.objects.filter(InsertedBy__isnull=True)

    if campaign_id:
        unassigned_data = unassigned_data.filter(Campaign_id=campaign_id)

    if not unassigned_data.exists():
        messages.info(request, "No unassigned AlphaData found for selected campaign.")
        return redirect('core:alpha_data_list')

    # Round-robin assign
    assign_cycle = cycle(sales_users)
    assigned_count = 0

    for alpha in unassigned_data:
        assign_to_user = next(assign_cycle)
        alpha.InsertedBy = assign_to_user
        alpha.save()

        # Create assignment
        assignment = Assignment.objects.create(
            alpha_data=alpha,
            assign_to=assign_to_user,
            assign_by=user,
            remark="Auto-assigned via campaign button",
            is_active=True
        )

        AssignmentHistory.objects.create(
            Assignment=assignment,
            History=f"Auto-assigned to {assign_to_user.UserName} by {user.UserName}",
            created_at=timezone.now()
        )
        assigned_count += 1

    campaign_name = Campaign.objects.filter(Id=campaign_id).first().CampaignTitle if campaign_id else "All Campaigns"
    messages.success(request, f"{assigned_count} record(s) auto-assigned from {campaign_name}.")
    return redirect('core:alpha_data_list')

def assign_alphadata_to_user(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    if request.method == "POST":
        alpha_ids = request.POST.getlist("alpha_ids")
        user_id = request.POST.get("usermaster_id")

        if alpha_ids and user_id:
            try:
                assign_to_user = UserMaster.objects.get(id=user_id)

                assigned_count = 0
                for alpha_id in alpha_ids:
                    try:
                        alpha = AlphaData.objects.get(id=alpha_id)

                        # Update InsertedBy field
                        alpha.InsertedBy = assign_to_user
                        alpha.save()

                        # Save Assignment
                        assignment = Assignment.objects.create(
                            alpha_data=alpha,
                            assign_to=assign_to_user,
                            assign_by=user,
                            remark="Auto-assigned from Alpha Data List",
                            is_active=True
                        )

                        # Save AssignmentHistory
                        AssignmentHistory.objects.create(
                            Assignment=assignment,
                            History=f"Assigned to {assign_to_user.UserName} by {user.UserName}",
                            created_at=timezone.now()
                        )

                        assigned_count += 1

                    except AlphaData.DoesNotExist:
                        continue

                messages.success(request, f"{assigned_count} record(s) assigned to {assign_to_user.UserName} and logged in history.")

            except UserMaster.DoesNotExist:
                messages.error(request, "Selected user does not exist.")
        else:
            messages.warning(request, "Please select at least one record and a user.")

    return redirect('core:alpha_data_list')

# =======================================================================================
# Reassign Alpha Data Views
# =======================================================================================
def reassign_alphadata(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Sales Executives / Managers list - scoped strictly to tenant
    users = (
        get_tenant_queryset(
            UserMaster.objects.filter(
                Q(UserRole__RoleTitle__icontains="Sales") | Q(UserRole__RoleTitle__icontains="sales"),
                IsActive=True
            ), request
        ).annotate(
            assign_count=Count('inserted_alphadata', filter=Q(inserted_alphadata__IsActive=True))
        )
    )

    current_user_id = request.GET.get('current_user')
    status_filter = request.GET.get('status_filter', '')

    # Base queryset — active leads scoped to tenant
    alpha_data_qs = get_tenant_queryset(
        AlphaData.objects.filter(
            IsActive=True
        ).select_related(
            'DataSource', 'InsertedBy', 'company', 'property'
        ).prefetch_related(
            'assignment_set__attend__Status',
            'assignment_set__attend__ConfirmSubStatus'
        ), request
    )

    if current_user_id == 'null':
        alpha_data_qs = alpha_data_qs.filter(InsertedBy__isnull=True)
    elif current_user_id:
        alpha_data_qs = alpha_data_qs.filter(InsertedBy_id=current_user_id)
    
    # Apply status filter if provided
    if status_filter:
        if status_filter == 'no_status':
            alpha_data_qs = alpha_data_qs.filter(
                ~Exists(Assignment.objects.filter(
                    alpha_data=OuterRef('pk'),
                    attend__isnull=False
                ))
            )
        else:
            alpha_data_qs = alpha_data_qs.filter(
                assignment__attend__Status__Status=status_filter
            ).distinct()

    # Get distinct status values for filter dropdown (only from active leads)
    status_values = StatusMaster.objects.filter(
        IsActive=True, 
        attend__Assignment__alpha_data__in=alpha_data_qs
    ).distinct().values_list('Status', flat=True)

    # ✅ Handle AJAX POST
    if request.method == "POST":
        alpha_ids = request.POST.getlist("alpha_ids")
        reassign_to_id = request.POST.get("reassign_to")

        if not alpha_ids or not reassign_to_id:
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return JsonResponse({"status": "error", "message": "Please select at least one record and a user."})
            messages.warning(request, "Please select at least one record and a user to reassign.")
            return redirect('core:reassign_alphadata')

        # Resolve target user (or None)
        new_user = None
        if reassign_to_id != 'null':
            try:
                new_user = UserMaster.objects.get(id=int(reassign_to_id), IsActive=True)
            except (UserMaster.DoesNotExist, ValueError):
                return JsonResponse({"status": "error", "message": "Selected user not found."})

        reassigned_count = 0
        skipped_inactive = 0
        alpha_to_update = []
        assignments_to_update = []
        assignment_histories = []
        
        for alpha_id in alpha_ids:
            try:
                # Only reassign active leads — never touch deactivated ones
                alpha = AlphaData.objects.get(id=alpha_id, IsActive=True)
                old_user = alpha.InsertedBy

                if old_user == new_user:
                    continue

                alpha.InsertedBy = new_user
                alpha.ModifiedTs = timezone.now()
                alpha_to_update.append(alpha)

                # Handle assignment using get_or_create
                if new_user:
                    assignment, created = Assignment.objects.get_or_create(
                        alpha_data=alpha,
                        defaults={
                            'assign_to': new_user,
                            'assign_by': user,
                            'assign_ts': timezone.now(),
                            'is_active': True,
                        }
                    )
                    if not created:
                        assignment.assign_to = new_user
                        assignment.assign_by = user
                        assignment.assign_ts = timezone.now()
                        assignment.is_active = True
                        assignments_to_update.append(assignment)
                else:
                    # If new_user is None, deactivate any existing assignment
                    try:
                        assignment = Assignment.objects.get(alpha_data=alpha)
                        assignment.is_active = False
                        assignments_to_update.append(assignment)
                    except Assignment.DoesNotExist:
                        assignment = None

                # History log
                assignment_histories.append(AssignmentHistory(
                    Assignment=assignment if assignment else None,
                    History=f"Reassigned from {old_user.UserName if old_user else 'Unassigned'} "
                            f"to {new_user.UserName if new_user else 'Unassigned'} by {user.UserName}",
                    created_at=timezone.now()
                ))

                reassigned_count += 1
            except AlphaData.DoesNotExist:
                # Either doesn't exist or was deactivated between page load and submit
                skipped_inactive += 1
                continue

        # Bulk operations
        if alpha_to_update:
            AlphaData.objects.bulk_update(alpha_to_update, ['InsertedBy', 'ModifiedTs'])
        
        if assignments_to_update:
            Assignment.objects.bulk_update(assignments_to_update, 
                                         ['assign_to', 'assign_by', 'assign_ts', 'is_active'])
        
        if assignment_histories:
            AssignmentHistory.objects.bulk_create(assignment_histories)

        msg = f"{reassigned_count} record(s) reassigned successfully." if reassigned_count else "No new reassignment was needed."
        if skipped_inactive:
            msg += f" {skipped_inactive} record(s) were skipped (inactive or removed)."

        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({"status": "success" if reassigned_count else "info", "message": msg})

        messages.success(request, msg)
        return redirect('core:reassign_alphadata')

    # Use iterator() for large datasets and limit to reasonable number
    alpha_data_list = list(alpha_data_qs[:10000])
    
    # Annotate each AlphaData with its latest status
    alpha_data_with_status = []
    for data in alpha_data_list:
        latest_status = data.get_last_status()
        data.latest_status_text = latest_status['status'] if latest_status else None
        data.latest_substatus_text = latest_status['sub_status'] if latest_status else None
        alpha_data_with_status.append(data)

    context = {
        'users': users,
        'alpha_data': alpha_data_with_status,
        'selected_user_id': current_user_id,
        'status_values': status_values,
        'selected_status': status_filter,
        'user': user,
    }
    return render(request, 'core/reassign_alphadata.html', context)

def export_alphadata_xlsx(request):
    """
    Export filtered AlphaData to Excel format
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # 🔍 DEBUG: print AlphaData fields
    from core.models import AlphaData
    print("==== AlphaData Fields ====")
    for f in AlphaData._meta.get_fields():
        print(f.name, type(f))
    print("==========================")
    
    # Get filter parameters
    current_user_id = request.GET.get('current_user')
    status_filter = request.GET.get('status_filter', '')

    # Base queryset with the same filtering logic as the main view
    alpha_data_qs = AlphaData.objects.select_related(
        'DataSource', 'InsertedBy'
    ).prefetch_related(
        'assignment_set__attend__Status',
        'assignment_set__attend__ConfirmSubStatus'
    ).only(
        'id', 'CompanyName', 'PersonName', 'PersonContactNumber1', 
        'PersonEmailId', 'Sectors', 'ModifiedTs', 'DataSource_id',
        'InsertedBy_id', 'InsertedBy__UserName'
    )

    if current_user_id == 'null':
        alpha_data_qs = alpha_data_qs.filter(InsertedBy__isnull=True)
    elif current_user_id:
        alpha_data_qs = alpha_data_qs.filter(InsertedBy_id=current_user_id)
    
    # Apply status filter if provided
    if status_filter:
        if status_filter == 'no_status':
            alpha_data_qs = alpha_data_qs.filter(
                ~Exists(Assignment.objects.filter(
                    alpha_data=OuterRef('pk'),
                    attend__isnull=False
                ))
            )
        else:
            alpha_data_qs = alpha_data_qs.filter(
                assignment__attend__Status__Status=status_filter
            ).distinct()

    # Get the data with optimized query
    alpha_data_list = alpha_data_qs[:10000]
    
    # Prepare data for export
    export_data = []
    for data in alpha_data_list:
        latest_status = data.get_last_status()
        
        '''
        export_data.append({
            'ID': data.id,
            'Company Name': data.CompanyName or '',
            'Person Name': data.PersonName or '',
            'Contact Number': data.PersonContactNumber1 or '',
            'Email': data.PersonEmailId or '',
            'Sectors': data.Sectors or '',
            'Data Source': data.DataSource.DataSourceName if data.DataSource else '',
            'Assigned To': data.InsertedBy.UserName if data.InsertedBy else 'Not Assigned',
            'Status': latest_status['status'] if latest_status else 'No Status',
            'Sub Status': latest_status['sub_status'] if latest_status else '',
            'Last Modified': data.ModifiedTs.strftime('%Y-%m-%d %H:%M:%S') if data.ModifiedTs else '',
        })
        '''
        export_data.append({
        'ID': data.id,
        'Company Name': data.Company.CompanyName if data.Company else '',
        'Person Name': data.PersonName or '',
        'Contact Number': data.PersonContactNumber1 or '',
        'Email': data.PersonEmailId or '',
        'Sectors': data.Sectors or '',
        'Data Source': data.DataSource.DataSourceName if data.DataSource else '',
        'Assigned To': data.InsertedBy.UserName if data.InsertedBy else 'Not Assigned',
        'Status': latest_status['status'] if latest_status else 'No Status',
        'Sub Status': latest_status['sub_status'] if latest_status else '',
        'Last Modified': data.ModifiedTs.strftime('%Y-%m-%d %H:%M:%S') if data.ModifiedTs else '',
        })

    # Create DataFrame
    df = pd.DataFrame(export_data)
    
    # Create Excel file in memory
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Alpha Data', index=False)
        
        # Auto-adjust columns' width
        worksheet = writer.sheets['Alpha Data']
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    # Prepare response
    output.seek(0)
    
    # Create filename with timestamp and filters
    filename_parts = ['alpha_data_export']
    if current_user_id:
        if current_user_id == 'null':
            filename_parts.append('unassigned')
        else:
            try:
                user_obj = UserMaster.objects.get(id=current_user_id)
                filename_parts.append(user_obj.UserName.replace(' ', '_').lower())
            except UserMaster.DoesNotExist:
                pass
    if status_filter:
        filename_parts.append(status_filter.replace(' ', '_').lower())
    
    filename = f"{'_'.join(filename_parts)}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response

# =======================================================================================
# Assignment Detail Edit
# =======================================================================================
def assignment_detail_edit(request, alpha_id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    alpha = get_object_or_404(AlphaData, id=alpha_id)

    if request.method == 'POST':
        form = AlphaDataEditForm(request.POST, instance=alpha)
        if form.is_valid():
            updated_alpha = form.save(commit=False)
            updated_alpha.ModifiedBy = user
            updated_alpha.save()
            messages.success(request, "Lead info updated successfully.")
            return redirect('core:assignment_detail', alpha_id=alpha_id)
    else:
        form = AlphaDataEditForm(instance=alpha)

    return render(request, 'core/assignment_detail_edit.html', {
        'form': form,
        'alpha': alpha,
        'topics': Topic.objects.all(),
        'campaigns': Campaign.objects.all(),
        'user': user,
    })

# =======================================================================================
# Admin Salesperson Management Views
# =======================================================================================
def admin_salesperson_list(request):
    """
    Admin view to list salespersons and their performance scoped to tenant
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Check if user has admin or manager role
    if user.UserRole and not (user.UserRole.CanAccessSalesExecutive or user.UserRole.CanAccessMonitor):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('core:home')
    
    # Get sales executive users scoped to tenant
    sales_executive_role = RoleMaster.objects.filter(
        Q(RoleTitle__icontains='sales') | 
        Q(RoleTitle__icontains='Sales')
    ).first()
    
    base_users = get_tenant_queryset(UserMaster.objects.filter(IsActive=True), request)
    if sales_executive_role:
        base_users = base_users.filter(UserRole=sales_executive_role)

    salespersons = base_users.annotate(
        total_leads=Count('inserted_alphadata'),
        assigned_leads=Count('assigned_tasks'),
        confirmed_leads=Count(
            'assigned_tasks',
            filter=Q(assigned_tasks__attend__Status__Status='Confirm')
        ),
        interested_leads=Count(
            'assigned_tasks',
            filter=Q(assigned_tasks__attend__Status__Status='Interested')
        ),
        total_confirm_value=Sum(
            'assigned_tasks__attend__ConfirmValue',
            filter=Q(assigned_tasks__attend__Status__Status='Confirm')
        )
    ).order_by('UserName')
    
    # Get filter parameters
    search_query = request.GET.get('search', '')
    if search_query:
        salespersons = salespersons.filter(
            Q(UserName__icontains=search_query) |
            Q(Email__icontains=search_query) |
            Q(PrimaryContact__icontains=search_query)
        )
    
    # Calculate performance metrics
    performance_data = []
    for salesperson in salespersons:
        # Calculate conversion rates
        total_assigned = salesperson.assigned_leads or 0
        confirmed = salesperson.confirmed_leads or 0
        interested = salesperson.interested_leads or 0
        
        conversion_rate = 0
        if total_assigned > 0:
            conversion_rate = (confirmed / total_assigned) * 100
        
        performance_data.append({
            'salesperson': salesperson,
            'total_leads': salesperson.total_leads or 0,
            'assigned_leads': total_assigned,
            'confirmed_leads': confirmed,
            'interested_leads': interested,
            'total_confirm_value': salesperson.total_confirm_value or 0,
            'conversion_rate': round(conversion_rate, 2),
            'avg_confirm_value': 0
        })
    
    # Sort by performance (customizable)
    sort_by = request.GET.get('sort_by', 'total_confirm_value')
    if sort_by == 'conversion_rate':
        performance_data.sort(key=lambda x: x['conversion_rate'], reverse=True)
    elif sort_by == 'confirmed_leads':
        performance_data.sort(key=lambda x: x['confirmed_leads'], reverse=True)
    else:  # default sort by total confirm value
        performance_data.sort(key=lambda x: x['total_confirm_value'], reverse=True)
    
    # Pagination
    paginator = Paginator(performance_data, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'user': user,
        'performance_data': page_obj,
        'search_query': search_query,
        'sort_by': sort_by,
        'total_salespersons': len(performance_data),
        'total_confirmed_value': sum(item['total_confirm_value'] for item in performance_data),
        'avg_conversion_rate': round(sum(item['conversion_rate'] for item in performance_data) / len(performance_data) if performance_data else 0, 2),
    }
    
    return render(request, 'core/admin_salesperson_list.html', context)

def admin_salesperson_detail(request, salesperson_id):
    """
    Admin view to see detailed information about a specific salesperson scoped to tenant
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Check if user has admin or manager role
    if user.UserRole and not (user.UserRole.CanAccessSalesExecutive or user.UserRole.CanAccessMonitor):
        messages.error(request, "You don't have permission to access this page.")
        return redirect('core:home')
    
    # Get salesperson with tenant ownership check
    salesperson = get_object_or_404(UserMaster, id=salesperson_id, IsActive=True)
    verify_tenant_ownership(salesperson, request)
    
    # Get date range filters
    date_range = request.GET.get('date_range', 'this_month')
    today = timezone.now()
    
    # Date range logic
    if date_range == 'today':
        start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = today
    elif date_range == 'yesterday':
        yesterday = today - timedelta(days=1)
        start_date = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)
    elif date_range == 'this_week':
        start_date = today - timedelta(days=today.weekday())
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = today
    elif date_range == 'last_week':
        end_of_last_week = today - timedelta(days=today.weekday() + 1)
        start_date = end_of_last_week - timedelta(days=6)
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_date = end_of_last_week.replace(hour=23, minute=59, second=59, microsecond=999999)
    elif date_range == 'this_month':
        start_date = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_date = today
    elif date_range == 'last_month':
        first_day_of_this_month = today.replace(day=1)
        last_day_of_last_month = first_day_of_this_month - timedelta(days=1)
        start_date = last_day_of_last_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_date = last_day_of_last_month.replace(hour=23, minute=59, second=59, microsecond=999999)
    else:
        start_date = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        end_date = today
    
    # Get all assignments for this salesperson
    assignments = Assignment.objects.filter(
        assign_to=salesperson,
        is_active=True
    ).select_related(
        'alpha_data',
        'alpha_data__DataSource',
        'alpha_data__company',
        'alpha_data__property',
        'attend__Status',
        'attend__ConfirmSubStatus'
    ).prefetch_related()
    
    # Filter by date range
    assignments = assignments.filter(assign_ts__range=[start_date, end_date])
    
    # Status filter
    status_filter = request.GET.get('status', '')
    if status_filter:
        if status_filter == 'no_status':
            assignments = assignments.filter(attend__isnull=True)
        else:
            assignments = assignments.filter(attend__Status__Status=status_filter).distinct()
    
    # Company filter
    company_filter = request.GET.get('company', '')
    if company_filter:
        assignments = assignments.filter(alpha_data__company_id=company_filter)
    
    # Data Source filter
    data_source_filter = request.GET.get('data_source', '')
    if data_source_filter:
        assignments = assignments.filter(alpha_data__DataSource_id=data_source_filter)
    
    # Get statistics
    total_assignments = assignments.count()
    
    # Calculate status counts
    status_counts = {
        'Confirm': assignments.filter(attend__Status__Status='Confirm').count(),
        'Interested': assignments.filter(attend__Status__Status='Interested').count(),
        'Whatsapp Done': assignments.filter(attend__Status__Status='Whatsapp Done').count(),
        'Mail Done': assignments.filter(attend__Status__Status='Mail Done').count(),
        'No Status': assignments.filter(attend__isnull=True).count(),
    }
    
    total_confirm_value = assignments.filter(
        attend__Status__Status='Confirm'
    ).aggregate(
        total_confirm=Sum('attend__ConfirmValue')
    )['total_confirm'] or 0
    
    # Calculate conversion rate
    conversion_rate = 0
    if total_assignments > 0:
        conversion_rate = (status_counts['Confirm'] / total_assignments) * 100
    
    # Get timeline data for chart
    timeline_data = {}
    if date_range in ['this_month', 'last_month', 'this_week', 'last_week']:
        # Create a list of dates in the range
        current_date = start_date
        while current_date <= end_date:
            if date_range in ['this_week', 'last_week']:
                date_key = current_date.strftime('%a')
            else:
                date_key = current_date.strftime('%d')
            
            timeline_data[date_key] = assignments.filter(
                assign_ts__date=current_date.date()
            ).count()
            current_date += timedelta(days=1)
    
    # Get recent activity
    recent_activity = Attend.objects.filter(
        Assignment__assign_to=salesperson,
        AttendDateTime__range=[start_date, end_date]
    ).select_related(
        'Assignment__alpha_data',
        'Status',
        'ConfirmSubStatus'
    ).order_by('-AttendDateTime')[:10]
    
    # Get top performing properties/companies
    top_properties = assignments.values(
        'alpha_data__property__property_name'
    ).annotate(
        count=Count('id'),
        confirm_count=Count('id', filter=Q(attend__Status__Status='Confirm')),
        confirm_value=Sum('attend__ConfirmValue', filter=Q(attend__Status__Status='Confirm'))
    ).exclude(alpha_data__property__isnull=True).order_by('-confirm_value')[:5]
    
    top_companies = assignments.values(
        'alpha_data__company__CompanyName'
    ).annotate(
        count=Count('id'),
        confirm_count=Count('id', filter=Q(attend__Status__Status='Confirm'))
    ).exclude(alpha_data__company__isnull=True).order_by('-confirm_count')[:5]
    
    # Get available filters
    available_companies = Company.objects.filter(
        IsActive=True,
        properties__alpha_data__assignment__assign_to=salesperson
    ).distinct().order_by('CompanyName')
    
    available_data_sources = DataSource.objects.filter(
        IsActive=True,
        alphadata__assignment__assign_to=salesperson
    ).distinct().order_by('DataSourceName')
    
    # Get assignments list for table
    assignments_list = list(assignments[:500])
    
    context = {
        'user': user,
        'salesperson': salesperson,
        'assignments': assignments_list,
        'total_assignments': total_assignments,
        'status_counts': status_counts,
        'total_confirm_value': total_confirm_value,
        'conversion_rate': round(conversion_rate, 2),
        'timeline_data': timeline_data,
        'recent_activity': recent_activity,
        'top_properties': top_properties,
        'top_companies': top_companies,
        'available_companies': available_companies,
        'available_data_sources': available_data_sources,
        'date_range': date_range,
        'status_filter': status_filter,
        'company_filter': company_filter,
        'data_source_filter': data_source_filter,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'core/admin_salesperson_detail.html', context)

def admin_salesperson_performance_export(request, salesperson_id):
    """
    Export salesperson performance data to Excel
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user
    
    # Get salesperson
    try:
        salesperson = UserMaster.objects.get(id=salesperson_id, IsActive=True)
    except UserMaster.DoesNotExist:
        messages.error(request, "Salesperson not found.")
        return redirect('core:admin_salesperson_list')
    
    # Get assignments
    assignments = Assignment.objects.filter(
        assign_to=salesperson,
        is_active=True
    ).select_related(
        'alpha_data',
        'alpha_data__DataSource',
        'alpha_data__company',
        'alpha_data__property'
    ).prefetch_related(
        'attend_set__Status',
        'attend_set__ConfirmSubStatus'
    ).order_by('-assign_ts')
    
    # Prepare data for export
    export_data = []
    for assignment in assignments[:1000]:
        latest_attend = assignment.attend_set.order_by('-AttendDateTime').first()
        
        export_data.append({
            'Assignment ID': assignment.id,
            'Customer Name': assignment.alpha_data.customer_name or '',
            'Customer Mobile': assignment.alpha_data.customer_mobile or '',
            'Customer Email': assignment.alpha_data.customer_email or '',
            'Company': assignment.alpha_data.company.CompanyName if assignment.alpha_data.company else '',
            'Property': assignment.alpha_data.property.property_name if assignment.alpha_data.property else '',
            'Data Source': assignment.alpha_data.DataSource.DataSourceName if assignment.alpha_data.DataSource else '',
            'Assigned Date': assignment.assign_ts.strftime('%Y-%m-%d %H:%M:%S') if assignment.assign_ts else '',
            'Last Status': latest_attend.Status.Status if latest_attend and latest_attend.Status else 'No Status',
            'Sub Status': latest_attend.ConfirmSubStatus.SubStatus if latest_attend and latest_attend.ConfirmSubStatus else '',
            'Confirm Value': float(latest_attend.ConfirmValue) if latest_attend and latest_attend.ConfirmValue else 0,
            'Status Date': latest_attend.AttendDateTime.strftime('%Y-%m-%d %H:%M:%S') if latest_attend else '',
            'Remarks': latest_attend.StatusRemark if latest_attend else '',
        })
    
    # Create DataFrame
    df = pd.DataFrame(export_data)
    
    # Create Excel file in memory
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Salesperson Performance', index=False)
        
        # Auto-adjust columns' width
        worksheet = writer.sheets['Salesperson Performance']
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    # Prepare response
    output.seek(0)
    
    filename = f"salesperson_performance_{salesperson.UserName.replace(' ', '_')}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    return response
    
@require_http_methods(["GET", "POST"])
def ajax_add_property_media(request, property_id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return JsonResponse({'status': 'error', 'message': 'Unauthorized'}, status=401)

    property_obj = get_object_or_404(Property, id=property_id)

    media_type = request.POST.get('media_type')
    title = request.POST.get('title', '')
    is_cover = request.POST.get('is_cover') == 'true'
    uploaded = request.FILES.get('uploaded_file')
    url = request.POST.get('google_drive_url')

    if not media_type or (not uploaded and not url):
        return JsonResponse({
            'status': 'error',
            'message': 'Media type and either a file or a URL are required'
        }, status=400)

    drive_file_id = None
    if uploaded:
        from django.core.files.storage import default_storage
        file_path = default_storage.save(f"property_images/{property_obj.id}_{uploaded.name}", uploaded)
        url = default_storage.url(file_path)

        try:
            folder_id = get_property_folder(property_obj)
            drive_file_id, _ = upload_file_return_ids(uploaded, folder_id)
        except Exception as e:
            logger.warning(f"Drive backup skipped for AJAX upload {uploaded.name}: {e}")

    if is_cover:
        PropertyMedia.objects.filter(property=property_obj, is_cover=True).update(is_cover=False)

    media = PropertyMedia.objects.create(
        property=property_obj,
        media_type=media_type,
        title=title,
        google_drive_url=url,
        drive_file_id=drive_file_id,
        is_cover=is_cover
    )

    return JsonResponse({
        'status': 'success',
        'media': {
            'id': media.id,
            'media_type': media.media_type,
            'title': media.title,
            'google_drive_url': media.google_drive_url,
            'is_cover': media.is_cover,
        }
    })
@require_http_methods(["GET", "POST"])
def delete_property_brochure(request, property_id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)

    property_obj = get_object_or_404(Property, id=property_id)

    try:
        if property_obj.brochure_drive_file_id:
            try:
                delete_file(property_obj.brochure_drive_file_id)
            except Exception as e:
                logger.error(f"Drive delete failed for brochure of property {property_id}: {e}")

        property_obj.brochure_drive_url = None
        property_obj.brochure_drive_file_id = None
        property_obj.save(update_fields=['brochure_drive_url', 'brochure_drive_file_id'])

        return JsonResponse({'success': True, 'message': 'Brochure deleted successfully'})

    except Exception as e:
        logger.error(f"Error deleting brochure for property {property_id}: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
        
@require_http_methods(["GET", "POST"])
def delete_property_media(request, media_id):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return JsonResponse({'success': False, 'error': 'Unauthorized'}, status=403)

    try:
        media = PropertyMedia.objects.get(id=media_id)

        if media.drive_file_id:
            try:
                delete_file(media.drive_file_id)
            except Exception as e:
                logger.error(f"Drive delete failed for media {media_id}: {e}")
                # Continue with DB delete even if Drive delete fails — don't block the user

        media.delete()

        return JsonResponse({
            'success': True,
            'message': 'Media deleted successfully'
        })

    except PropertyMedia.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Media not found'
        }, status=404)

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import DirectEnquiry
from .serializers import DirectEnquirySerializer


@api_view(['POST'])
def api_create_enquiry(request):
    serializer = DirectEnquirySerializer(
        data=request.data,
        context={'request': request}
    )

    if serializer.is_valid():
        enquiry = serializer.save()
        return Response(
            {"success": True, "enquiry_id": enquiry.id},
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


from django.http import HttpResponse
import openpyxl
from openpyxl.styles import Font
from .models import Property


def export_property_excel(request):
    properties = get_tenant_queryset(
        Property.objects.select_related('company').filter(IsActive=True), request
    ).order_by('-CreatedTs')

    # Create workbook
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Property List"

    # Header Row
    headers = [
        "Property Name",
        "Property Code",
        "Category",
        "Company",
        "Sales Status",
        "Availability",
        "Price",
        "Created Date"
    ]

    ws.append(headers)

    # Make header bold
    for cell in ws[1]:
        cell.font = Font(bold=True)

    # Data Rows
    for p in properties:
        ws.append([
            p.property_name,
            p.property_code,
            p.get_property_category_display(),
            p.company.CompanyName if p.company else "",
            p.get_sales_status_display(),
            p.get_availability_status_display(),
            p.price,
            p.CreatedTs.strftime("%d-%m-%Y %H:%M")
        ])

    # Response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename=Property_List.xlsx'

    wb.save(response)
    return response

# =======================================================================================
# Public Portal Views
# =======================================================================================

def tenant_website_settings(request):
    """
    Allows CRM Tenant Owners to select their Website Template (Template 1, 2, or 3)
    and update company contact details, logo, colors, and about text for THEIR OWN company.
    Superadmins are restricted from modifying tenant website templates.
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    # Superadmins manage platform tenants via Superadmin Console and do not edit tenant website templates
    if is_superuser_request(request, user):
        messages.info(request, "Website & Template customization is reserved for individual Tenant Owners. Superadmins manage platform tenants via the SaaS Superadmin Console.")
        return redirect('core:home')

    tenant = getattr(request, 'tenant', None)
    if hasattr(user, 'company') and user.company and user.company.IsActive:
        tenant = user.company

    if not tenant:
        messages.error(request, "Access denied. Your user account is not assigned to an active organization.")
        return redirect('core:home')

    if request.method == 'POST':
        form = TenantWebsiteSettingsForm(request.POST, request.FILES, instance=tenant)
        if form.is_valid():
            company_obj = form.save(commit=False)
            company_obj.ModifiedBy = user
            company_obj.save()
            template_labels = {
                'template_1': 'Template 1 - Classic Luxury',
                'template_2': 'Template 2 - Modern Minimalist',
                'template_3': 'Template 3 - Architectural Dark',
            }
            tpl_label = template_labels.get(company_obj.website_template, company_obj.website_template)
            messages.success(request, f"Website settings for '{company_obj.CompanyName}' updated live! Template set to '{tpl_label}'.")
            return redirect('core:home')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = TenantWebsiteSettingsForm(instance=tenant)

    context = {
        'user': user,
        'form': form,
        'company': tenant,
        'selected_template': getattr(tenant, 'website_template', 'template_1') or 'template_1',
    }
    return render(request, 'core/website_settings.html', context)


def portal_home(request):
    """
    Public portal homepage for active tenant.
    Resolves request.tenant (via subdomain, custom domain, or query param).
    Strictly filters properties and applies template choice for THAT tenant.
    """
    tenant = getattr(request, 'tenant', None)
    if not tenant:
        param_company_id = request.GET.get('company_id') or request.GET.get('tenant_id')
        if param_company_id and str(param_company_id).isdigit():
            tenant = Company.objects.filter(pk=int(param_company_id), IsActive=True).first()
        elif request.GET.get('tenant'):
            tenant = Company.objects.filter(subdomain__iexact=request.GET.get('tenant'), IsActive=True).first()

    properties = get_tenant_queryset(
        Property.objects.filter(IsActive=True), request
    ).order_by('-id')

    if not properties.exists() and tenant:
        properties = Property.objects.filter(company=tenant, IsActive=True).order_by('-id')

    property_cards = []
    banner_items = []

    for index, p in enumerate(properties):
        cover = p.media.filter(media_type='image', is_cover=True, IsActive=True).first()
        if not cover:
            cover = p.media.filter(media_type='image', IsActive=True).first()

        property_cards.append({
            'property': p,
            'cover': cover
        })

        # Collect active property images for hero background slider
        images = p.media.filter(media_type='image', IsActive=True).order_by('-is_cover', '-CreatedTs')
        for img in images:
            banner_items.append({
                'property': p,
                'cover': img
            })

    selected_template = getattr(tenant, 'website_template', 'template_1') if tenant else 'template_1'
    if not selected_template:
        selected_template = 'template_1'
    if request.GET.get('preview_template'):
        selected_template = request.GET.get('preview_template')

    template_map = {
        'template_1': 'portal/index.html',
        'template_2': 'portal/index_template2.html',
        'template_3': 'portal/index_template3.html',
    }
    template_name = template_map.get(selected_template, 'portal/index.html')

    return render(request, template_name, {
        'tenant': tenant,
        'property_cards': property_cards[:8],
        'banner_items': banner_items,
        'category_choices': Property.PROPERTY_CATEGORY_CHOICES,
        'transaction_choices': Property.TRANSACTION_TYPE_CHOICES,
        'selected_template': selected_template,
    })

def public_property_list(request):
    tenant = getattr(request, 'tenant', None)
    if not tenant:
        param_company_id = request.GET.get('company_id') or request.GET.get('tenant_id')
        if param_company_id and str(param_company_id).isdigit():
            tenant = Company.objects.filter(pk=int(param_company_id), IsActive=True).first()
        elif request.GET.get('tenant'):
            tenant = Company.objects.filter(subdomain__iexact=request.GET.get('tenant'), IsActive=True).first()

    if tenant:
        properties = Property.objects.filter(company=tenant, IsActive=True)
    else:
        properties = Property.objects.filter(IsActive=True) if is_superuser_request(request) else Property.objects.none()

    # -------------------------
    # OR FILTER LOGIC
    # -------------------------
    filters = Q()

    category = request.GET.get('category')
    sub_type = request.GET.get('sub_type')
    transaction = request.GET.get('transaction')
    project_type = request.GET.get('project_type')
    unit_type = request.GET.get('unit_type')
    furnishing = request.GET.get('furnishing')

    if category:
        filters |= Q(property_category=category)

    if sub_type:
        filters |= Q(property_sub_type=sub_type)

    if transaction:
        filters |= Q(transaction_type=transaction)

    if project_type:
        filters |= Q(project_type=project_type)

    if unit_type:
        filters |= Q(unit_type=unit_type)

    if furnishing:
        filters |= Q(furnishing_status=furnishing)

    if filters != Q():
        properties = properties.filter(filters)

    properties = properties.order_by('-CreatedTs')

    # -------------------------
    # PAGINATION FIRST
    # -------------------------
    paginator = Paginator(properties, 6)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # -------------------------
    # BUILD PROPERTY CARDS ONLY FOR CURRENT PAGE
    # -------------------------
    property_cards = []

    for p in page_obj:
        cover = p.media.filter(is_cover=True).first()
        if not cover:
            cover = p.media.first()

        days_ago = (timezone.now().date() - p.CreatedTs.date()).days

        property_cards.append({
            'property': p,
            'cover': cover,
            'days_ago': days_ago
        })

    context = {
        'page_obj': page_obj,
        'property_cards': property_cards,
        'category_choices': Property.PROPERTY_CATEGORY_CHOICES,
        'sub_type_choices': Property.PROPERTY_SUB_TYPE_CHOICES,
        'transaction_choices': Property.TRANSACTION_TYPE_CHOICES,
        'project_type_choices': Property.PROJECT_TYPE_CHOICES,
        'unit_type_choices': Property.UNIT_TYPE_CHOICES,
        'furnishing_choices': Property.FURNISHING_STATUS_CHOICES,
    }

    return render(request, 'portal/property_list.html', context)

def public_property_detail(request, website_slug):
    tenant = getattr(request, 'tenant', None)
    if not tenant:
        param_company_id = request.GET.get('company_id') or request.GET.get('tenant_id')
        if param_company_id and str(param_company_id).isdigit():
            tenant = Company.objects.filter(pk=int(param_company_id), IsActive=True).first()
        elif request.GET.get('tenant'):
            tenant = Company.objects.filter(subdomain__iexact=request.GET.get('tenant'), IsActive=True).first()

    if tenant:
        properties = Property.objects.filter(company=tenant, IsActive=True)
    else:
        properties = Property.objects.filter(IsActive=True) if is_superuser_request(request) else Property.objects.none()

    property_obj = get_object_or_404(
        properties,
        website_slug=website_slug
    )
    cover_media = property_obj.media.filter(
        is_cover=True,
        IsActive=True
    ).first()    

    return render(request, 'portal/property_detail.html', {
        'property': property_obj,
        'cover_media':cover_media
    })
    
from django.shortcuts import render
from .services.content_load import load_site_content

def about_page(request):
    content = load_site_content()
    print("DEBUG CONTENT:", content)  # temporary debug
    return render(request, "portal/about.html", {
        "page_title": "About Us",
        "content": content.get("about", {})
    })


def contact_page(request):
    content = load_site_content()
    return render(request, "portal/contact.html", {
        "page_title": "Contact Us",
        "content": content.get("contact", {})
    })


def services_page(request):
    content = load_site_content()
    return render(request, "portal/services.html", {
        "page_title": "Our Services",
        "services": content.get("services", [])
    })
def privacy_policy(request):
    """
    Renders the static Privacy Policy page.
    """
    context = {
        "last_updated": "23 July 2026",  # update this whenever you revise the policy
    }
    return render(request, "portal/privacy_policy.html", context)   
# views.py
from django.http import JsonResponse
from django.views.decorators.http import require_POST
def company_quick_create(request):
    current_user = get_logged_in_user(request)
    if not current_user:
        return JsonResponse({'success': False, 'error': 'Not authenticated.'}, status=401)

    name = request.POST.get('CompanyName', '').strip()
    website = request.POST.get('CompanyWebsite', '').strip()
    sector = request.POST.get('CompanySector', '').strip()
    contact = request.POST.get('CompanyContactNo', '').strip()

    if not name:
        return JsonResponse({'success': False, 'error': 'Company name is required.'}, status=400)

    if Company.objects.filter(CompanyName__iexact=name).exists():
        return JsonResponse({'success': False, 'error': 'A company with this name already exists.'}, status=400)

    company = Company.objects.create(
        CompanyName=name,
        CompanyWebsite=website or None,
        CompanySector=sector or None,
        CompanyContactNo=contact or None,
        CreatedBy=current_user,
        ModifiedBy=current_user,
    )

    return JsonResponse({'success': True, 'id': company.id, 'name': company.CompanyName})

# views.py
from django.views.decorators.http import require_POST

# Map URL-safe model names to actual model classes + display names
DELETABLE_MODELS = {
    'direct-enquiry': (DirectEnquiry, 'Direct Enquiry'),
    'company': (Company, 'Company'),
    'property': (Property, 'Property'),
    'user': (UserMaster, 'User'),
    'role': (RoleMaster, 'Role'),
    'datasource': (DataSource, 'Data Source'),
    'campaign': (Campaign, 'Campaign'),
    'alphadata': (AlphaData, 'Alpha Data'),
}

@require_POST
def admin_delete_record(request, model_key, pk):
    """
    Generic delete endpoint for admin use across multiple tables.
    Soft-deletes if the model has IsActive, else hard-deletes.
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    if not is_admin_user(user):
        messages.error(request, "You don't have permission to delete records.")
        return redirect(request.META.get('HTTP_REFERER', 'core:home'))

    model_info = DELETABLE_MODELS.get(model_key)
    if not model_info:
        messages.error(request, "Invalid record type.")
        return redirect(request.META.get('HTTP_REFERER', 'core:home'))

    model_class, display_name = model_info
    obj = get_object_or_404(model_class, pk=pk)

    try:
        with transaction.atomic():
            if hasattr(obj, 'IsActive'):
                obj.IsActive = False
                obj.save(update_fields=['IsActive'])
                if isinstance(obj, Property):
                    p_code = obj.property_code or f"PROP-{obj.id:04d}"
                    transaction.on_commit(lambda: delete_property_from_thf(p_code))
                messages.success(request, f"{display_name} deactivated successfully.")
            else:
                if isinstance(obj, Property):
                    p_code = obj.property_code or f"PROP-{obj.id:04d}"
                    transaction.on_commit(lambda: delete_property_from_thf(p_code))
                obj.delete()
                messages.success(request, f"{display_name} deleted successfully.")

            # Cascade: deactivate linked AlphaData when a DirectEnquiry is deleted
            if model_key == 'direct-enquiry' and obj.customer_mobile:
                linked_alpha = AlphaData.objects.filter(
                    customer_mobile=obj.customer_mobile,
                    IsActive=True
                ).first()

                if linked_alpha:
                    # Release any active property reservation first
                    if linked_alpha.property and linked_alpha.property.reserved_for == linked_alpha:
                        linked_alpha.property.release_reservation()

                    linked_alpha.IsActive = False
                    linked_alpha.ModifiedBy = user
                    linked_alpha.save(update_fields=['IsActive', 'ModifiedBy'])

                    # Also deactivate the assignment so it disappears from "My Assignments"
                    Assignment.objects.filter(
                        alpha_data=linked_alpha,
                        is_active=True
                    ).update(is_active=False)

                    messages.info(request, f"Linked customer record ({linked_alpha.customer_name or linked_alpha.customer_mobile}) was also removed.")

    except Exception as e:
        messages.error(request, f"Error deleting {display_name}: {str(e)}")
        logger.error(f"Error deleting {model_key} #{pk}: {e}")

    return redirect(request.META.get('HTTP_REFERER', 'core:home'))

import qrcode
from io import BytesIO
from urllib.parse import quote

from django.http import HttpResponse
from django.shortcuts import render


UPI_ID = "ainex-tech-llp@idfcbank"
PAYEE_NAME = "Ainex Tech LLP"


def upi_payment(request):
    """
    Display UPI payment page and generate QR code.
    """

    qr_image = None
    upi_link = None
    amount = None
    customer_name = ""
    payment_note = ""

    if request.method == "POST":

        amount = request.POST.get("amount", "").strip()
        customer_name = request.POST.get("customer_name", "").strip()
        payment_note = request.POST.get("payment_note", "").strip()

        try:
            amount_value = float(amount)

            if amount_value <= 0:
                raise ValueError

            # Add customer name to transaction note if supplied
            note = payment_note or "CRM Payment"

            if customer_name:
                note = f"{note} - {customer_name}"

            # Create UPI payment URL
            upi_link = (
                f"upi://pay?"
                f"pa={quote(UPI_ID)}&"
                f"pn={quote(PAYEE_NAME)}&"
                f"am={amount_value:.2f}&"
                f"cu=INR&"
                f"tn={quote(note)}"
            )

            # Generate QR
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=10,
                border=4,
            )

            qr.add_data(upi_link)
            qr.make(fit=True)

            img = qr.make_image(
                fill_color="black",
                back_color="white"
            )

            # Convert image to base64 for template
            buffer = BytesIO()
            img.save(buffer, format="PNG")

            import base64

            qr_image = base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")

        except (ValueError, TypeError):
            amount = None

    return render(
        request,
        "core/upi_payment.html",
        {
            "qr_image": qr_image,
            "upi_link": upi_link,
            "amount": amount,
            "customer_name": customer_name,
            "payment_note": payment_note,
            "upi_id": UPI_ID,
            "payee_name": PAYEE_NAME,
        },
    ) 

 # views.py or a helpers.py
from django.conf import settings
from utilities.google_drive import find_or_create_folder, upload_file_return_ids, delete_file

def get_property_folder(property_obj):
    if property_obj.drive_folder_id:
        return property_obj.drive_folder_id

    folder_name = property_obj.property_code or f"property-{property_obj.id}"
    folder_id = find_or_create_folder(folder_name, settings.GOOGLE_DRIVE_ROOT_FOLDER_ID)

    property_obj.drive_folder_id = folder_id
    property_obj.save(update_fields=["drive_folder_id"])
    return folder_id


def switch_tenant(request, company_id):
    """
    Superadmin view to switch active tenant context.
    company_id = 0 clears active tenant to Platform Superadmin view.
    """
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster) or not is_superuser_request(request, user):
        messages.error(request, "Permission denied. Only Super Admins can switch organizations.")
        return redirect('core:home')

    if company_id == 0:
        request.session['active_company_id'] = None
        messages.info(request, "Switched to Platform Superadmin View (All Organizations).")
    else:
        try:
            company = Company.objects.get(pk=company_id, IsActive=True, provisioning_status='Active')
            request.session['active_company_id'] = company.id
            messages.success(request, f"Switched active workspace to {company.CompanyName}.")
        except Company.DoesNotExist:
            messages.error(request, "Selected organization does not exist or is inactive.")

    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('core:home')