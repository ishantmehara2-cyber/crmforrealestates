from django.shortcuts import render,redirect, get_object_or_404
from django.db.models import Count, Sum, Value, Q, Subquery, OuterRef, F, FloatField,CharField, DecimalField, Prefetch
from django.db.models.expressions import ExpressionWrapper, F
from django.db.models.functions import Coalesce, Greatest
from django.db.models.fields import FloatField
from django.http import HttpResponse, HttpResponseRedirect, HttpResponseForbidden
from datetime import datetime, timedelta
from django.utils import timezone
from django.conf import settings
from core.models import (AttendHistory, Property,Company, LeadProposal, Attend, Campaign,   AlphaData,  Assignment,UserMaster)
from core.tenant_utils import get_tenant_queryset

def superadmin_dashboard(request):
    user = get_logged_in_user(request)
    if isinstance(user, (HttpResponseRedirect, HttpResponse)):
        if getattr(settings, 'DEBUG', False):
            user = UserMaster.objects.filter(Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin')).first()
            if not user:
                user = UserMaster.objects.first()
        else:
            return user

    from core.models import Company, UserMaster, Property, Customer
    for c in Company.objects.all():
        c.tenant_admin = UserMaster.objects.filter(company=c).first()
    from django.core import signing

    # Generate Superadmin SSO Key
    sso_key = signing.dumps({'user_email': user.Email if user else 'super@platform.com', 'is_super': True})

    host_parts = request.get_host().split(':')
    current_port = host_parts[1] if len(host_parts) > 1 else '8001'

    companies = Company.objects.all().order_by('-id')
    for c in companies:
        c.tenant_admin = UserMaster.objects.filter(company=c).first()

    total_tenants = companies.count()
    total_users = UserMaster.objects.filter(IsActive=True).count()
    total_properties = Property.objects.filter(IsActive=True).count()
    total_customers = Customer.objects.filter(IsActive=True).count()

    return render(request, 'superadmin_dashboard.html', {
        'companies': companies,
        'sso_key': sso_key,
        'current_port': current_port,
        'total_tenants': total_tenants,
        'total_users': total_users,
        'total_properties': total_properties,
        'total_customers': total_customers,
        'user': user,
    })

def get_logged_in_user(request):
    user_email = request.session.get('user_email')
    if not user_email:
        if getattr(settings, 'DEBUG', False):
            admin_user = UserMaster.objects.filter(Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin')).first()
            if admin_user:
                return admin_user
        return redirect('core:login')
    try:
        return UserMaster.objects.get(Email=user_email)
    except UserMaster.DoesNotExist:
        request.session.flush()
        if getattr(settings, 'DEBUG', False):
            admin_user = UserMaster.objects.filter(Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin')).first()
            if admin_user:
                return admin_user
        return redirect('core:login')

def apply_date_filter(queryset, date_filter):
    today = timezone.now().date()
    if date_filter == 'today':
        return queryset.filter(CreatedTs__date=today)
    elif date_filter == 'yesterday':
        yesterday = today - timedelta(days=1)
        return queryset.filter(CreatedTs__date=yesterday)
    elif date_filter == 'this_week':
        start_week = today - timedelta(days=today.weekday())
        return queryset.filter(CreatedTs__date__gte=start_week)
    elif date_filter == 'last_week':
        start_last_week = today - timedelta(days=today.weekday() + 7)
        end_last_week = start_last_week + timedelta(days=6)
        return queryset.filter(CreatedTs__date__range=[start_last_week, end_last_week])
    elif date_filter == 'this_month':
        return queryset.filter(CreatedTs__month=today.month, CreatedTs__year=today.year)
    elif date_filter == 'last_month':
        last_month = today.month - 1 if today.month > 1 else 12
        year = today.year if today.month > 1 else today.year - 1
        return queryset.filter(CreatedTs__month=last_month, CreatedTs__year=year)
    return queryset

def get_proposal_groups_with_counts(proposals):
    groups = {
        "Sponsor": ["Platinum Sponsor", "Gold Sponsor", "Strategic Sponsor", "Sectorwise Sponsor", "Support Sponsor"],
        "Award": ["Award", "Business Excellence Award","Sector Wise Award"],
        "Dinner": ["Dinner with Ambassador"],
        "Delegates": ["Delegates"],
        "Incoming Delegation": ["Incoming Delegation"],
        "Outgoing Delegation": ["Outgoing Delegation"],
        "Exhibition Booth": ["Exhibition Booth"],
        "Corporate Membership": ["Corporate Membership"],
        "MoUs": ["MoUs"],
        "Joint Event": ["Joint Event"],
        "Success Story": ["Success Story"],
        "Coverpage + Story": ["Coverpage + Story"]
    }
    
    # Initialize all counts to 0
    result = {group: {'count': 0, 'titles': []} for group in groups}
    
    # Count all proposals normally
    proposal_counts = (
        LeadProposal.objects.filter(alphas__in=proposals)
        .values('LeadProposalTitle')
        .annotate(count=Count('alphas', distinct=True))
    )
    
    for item in proposal_counts:
        title = item['LeadProposalTitle']
        count = item['count']
        for group, titles in groups.items():
            if title in titles:  # Count for all groups including Delegates
                result[group]['count'] += count
                result[group]['titles'].append({
                    'title': title,
                    'count': count
                })
    
    return result
  
def get_sales_proposal_counts(filtered_alpha):
    sales_users = UserMaster.objects.filter(
        IsActive=True,
        UserRole__RoleTitle__in=['Sales', 'Sales Manager and Association/Chamber Data']
    )
    
    proposal_groups = get_proposal_groups()
    sales_proposal_counts = []
    
    for user in sales_users:
        user_leads = filtered_alpha.filter(InsertedBy=user)
        if not user_leads.exists():
            continue
            
        # Get all proposals for this user's leads
        proposals = LeadProposal.objects.filter(alphas__in=user_leads)
        
        # Count by group
        group_counts = {group: 0 for group in proposal_groups}
        total = 0
        
        for proposal in proposals:
            for group, titles in proposal_groups.items():
                if proposal.LeadProposalTitle in titles:
                    group_counts[group] += 1
                    total += 1
                    break
        
        sales_proposal_counts.append({
            'name': user.UserName,
            'designation': user.Designation,
            'groups': group_counts,
            'total': total
        })
    
    return sales_proposal_counts

def get_date_ranges():
    return {
        'today': 'Today',
        'yesterday': 'Yesterday',
        'this_week': 'This Week',
        'last_week': 'Last Week',
        'this_month': 'This Month',
        'last_month': 'Last Month',
        'all': 'All Time'
    }


def admin_dashboard(request):
    user = get_logged_in_user(request)
    if 'date_filter' not in request.GET:
        return redirect(f"{request.path}?date_filter=all")
    
    # Get filters from request
    selected_source = request.GET.get('source', 'all')
    date_filter = request.GET.get('date_filter', 'all')
    metric_filter = request.GET.get('metric', None)
    day_range = request.GET.get('day_range', None)
    proposal_group_filter = request.GET.get('proposal_group', None)
    
    # Base queryset scoped to tenant
    filtered_alpha = get_tenant_queryset(
        AlphaData.objects.filter(
            IsActive=True,
            InsertedBy__isnull=False
        ).select_related('DataSource', 'InsertedBy'), request
    ).only(
        'id', 'customer_name', 'CreatedTs', 'ModifiedTs',
        'DataSource__DataSourceName', 'InsertedBy__id', 'InsertedBy__UserName',
        'InsertedBy__Designation', 'InsertedBy__Email'
    )
    
    # Apply date filter
    filtered_alpha = apply_date_filter(filtered_alpha, date_filter)
    
    # Apply day range filter if specified
    if day_range and day_range.isdigit():
        days = int(day_range)
        cutoff_date = timezone.now() - timedelta(days=days)
        filtered_alpha = filtered_alpha.filter(CreatedTs__gte=cutoff_date)
    
    # Apply data source filter
    if selected_source != 'all':
        if selected_source == 'Unknown Source':
            filtered_alpha = filtered_alpha.filter(DataSource__isnull=True)
        else:
            filtered_alpha = filtered_alpha.filter(DataSource__DataSourceName=selected_source)

    # Get counts for display
    assigned_count = filtered_alpha.count()
    unassigned_count = get_tenant_queryset(
        AlphaData.objects.filter(
            IsActive=True,
            InsertedBy__isnull=True
        ), request
    ).count()
    
    # Data source counts
    data_source_counts = (
        get_tenant_queryset(
            AlphaData.objects.filter(IsActive=True), request
        )
        .values('DataSource__DataSourceName')
        .annotate(total_leads=Count('id'))
        .order_by('DataSource__DataSourceName')
    )
    
    filter_groups = get_proposal_groups()
    groups_with_counts = {group: {'count': 0, 'titles': []} for group in filter_groups.keys()}
    
    # Sales users with activity data
    all_sales_users = get_tenant_queryset(
        UserMaster.objects.filter(
            IsActive=True
        ).filter(
            Q(UserRole__RoleTitle='Sales') |
            Q(UserRole__RoleTitle='Sales Manager and Association/Chamber Data')
        ), request
    ).annotate(
        latest_attend=Subquery(
            AttendHistory.objects.filter(
                Attend__Assignment__assign_to=OuterRef('pk')
            ).order_by('-Timestamp').values('Timestamp')[:1]
        ),
        latest_lead=Subquery(
            AlphaData.objects.filter(
                InsertedBy=OuterRef('pk')
            ).order_by('-ModifiedTs').values('ModifiedTs')[:1]
        ),
        last_activity=Greatest('latest_attend', 'latest_lead')
    ).select_related('UserRole')

    # Build sales summary with proper status counting
    sales_summary = []
    
    # Pre-calculate status counts and confirmed values for all sales users
    status_counts = (
        Attend.objects.filter(
            Assignment__alpha_data__InsertedBy__in=all_sales_users,
            Assignment__alpha_data__in=filtered_alpha
        )
        .values(
            'Assignment__alpha_data__InsertedBy',
            'Status__Status'
        )
        .annotate(count=Count('id'))
    )
    
    confirmed_values = (
        Attend.objects.filter(
            Assignment__alpha_data__InsertedBy__in=all_sales_users,
            Assignment__alpha_data__in=filtered_alpha,
            Status__Status__iexact='confirm'
        )
        .values('Assignment__alpha_data__InsertedBy')
        .annotate(
            total_confirmed_value=Coalesce(
                Sum('ConfirmValue', output_field=DecimalField(max_digits=12, decimal_places=2)),
                0,
                output_field=DecimalField(max_digits=12, decimal_places=2)
            )
        )
    )
    
    # Convert to dictionaries for easy lookup
    interested_dict = {}
    confirmed_dict = {}
    confirmed_value_dict = {
        item['Assignment__alpha_data__InsertedBy']: item['total_confirmed_value']
        for item in confirmed_values
    }
    
    for item in status_counts:
        user_id = item['Assignment__alpha_data__InsertedBy']
        status = item['Status__Status'].lower()
        count = item['count']
        if status == 'interested':
            interested_dict[user_id] = count
        elif status == 'confirm':
            confirmed_dict[user_id] = count
    
    # Sales proposal counts
    sales_proposal_counts = []
    proposal_groups = get_proposal_groups().keys()

    for sales_user in all_sales_users:
        user_leads = filtered_alpha.filter(InsertedBy=sales_user)
        if not user_leads.exists():
            continue
            
        # Total leads
        total_leads = user_leads.count()
        
        # Attended leads
        attended_leads = user_leads.filter(
            assignment__attend__isnull=False
        ).distinct()
        total_attended = attended_leads.count()
        total_not_attended = total_leads - total_attended
        
        # Status counts
        interested_count = interested_dict.get(sales_user.id, 0)
        confirmed_count = confirmed_dict.get(sales_user.id, 0)
        confirmed_value = confirmed_value_dict.get(sales_user.id, 0)
        
        # Calculate proposals - set to 0 since relationship doesn't exist
        total_proposals = 0
        
        # Calculate lead value (Note: AlphaData doesn't have LeadValue field in your model)
        lead_value = 0  # Set to 0 since there's no LeadValue field
        
        record = {
            'person_id': sales_user.id,
            'person_name': sales_user.UserName,
            'designation': sales_user.Designation,
            'total_leads': total_leads,
            'total_attended': total_attended,
            'total_not_attended': total_not_attended,
            'total_interested': interested_count,
            'total_confirmed': confirmed_count,
            'confirmed_value': confirmed_value,
            'total_proposals': total_proposals,
            'total_lead_value': lead_value,
            'data_sources': list(user_leads.values_list(
                'DataSource__DataSourceName', flat=True
            ).distinct()),
            'first_activity': user_leads.earliest('CreatedTs').CreatedTs if user_leads.exists() else None,
            'last_activity': sales_user.last_activity,
            'last_activity_source': "Attend" if sales_user.latest_attend == sales_user.last_activity else "Lead",
        }
        sales_summary.append(record)
    
    # Apply metric-based sorting
    if metric_filter == 'proposals':
        sales_summary = sorted(sales_summary, key=lambda x: x['total_proposals'], reverse=True)
    elif metric_filter == 'value':
        sales_summary = sorted(sales_summary, key=lambda x: x['total_lead_value'], reverse=True)
    else:
        sales_summary = sorted(sales_summary, key=lambda x: x['total_lead_value'], reverse=True)
    
    # Calculate totals
    totals = {
        'total_leads': sum(r['total_leads'] for r in sales_summary),
        'total_attended': sum(r['total_attended'] for r in sales_summary),
        'total_not_attended': sum(r['total_not_attended'] for r in sales_summary),
        'total_interested': sum(r['total_interested'] for r in sales_summary),
        'total_confirmed': sum(r['total_confirmed'] for r in sales_summary),
        'total_confirmed_value': sum(r['confirmed_value'] for r in sales_summary),
        'total_proposals': sum(r['total_proposals'] for r in sales_summary),
        'total_lead_value': sum(r['total_lead_value'] for r in sales_summary),
    }
    
    # Proposal items for the dashboard - empty for now
    proposal_items = []
    
    # Confirmed substatus counts
    confirmed_substatus_counts = (
        Attend.objects.filter(
            Assignment__alpha_data__in=filtered_alpha
        )
        .exclude(ConfirmSubStatus__isnull=True)
        .values('ConfirmSubStatus__SubStatus')
        .annotate(count=Count('id'))
        .order_by('-count')
    )
    
    # Sales proposal counts - empty for now
    sales_proposal_counts = []
    overall_total = 0
    # dashboard/views.py — inside admin_dashboard(), after filtered_alpha is finalized

    transaction_type_counts = (
        filtered_alpha
        .values('customer_transaction_type')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    transaction_type_summary = {
        'Sale': 0,
        'Rent': 0,
        'RentSale': 0,
        'Lease': 0,
        'Unspecified': 0,
    }
    for item in transaction_type_counts:
        raw_key = item['customer_transaction_type'] or 'Unspecified'
        key = 'RentSale' if raw_key == 'Rent+Sale' else raw_key
        if key in transaction_type_summary:
            transaction_type_summary[key] = item['count']
        else:
            transaction_type_summary['Unspecified'] += item['count']

    context = {
        'sales_proposal_counts': sales_proposal_counts,
        'proposal_groups': proposal_groups,
        'overall_total': overall_total,
        'transaction_type_summary': transaction_type_summary,
        'groups_with_counts': groups_with_counts,
        'user': user,
        'sales_summary': sales_summary,
        'table_totals': totals,
        'confirmed_substatus_counts': confirmed_substatus_counts,
        'total_confirmed': sum(item['count'] for item in confirmed_substatus_counts),
        'assigned_leads_count': assigned_count,
        'unassigned_leads_count': unassigned_count,
        'unassigned_leads': AlphaData.objects.filter(
            IsActive=True,
            InsertedBy__isnull=True
        )[:10],
        'total_leads': totals['total_leads'],
        'total_lead_value': totals['total_lead_value'],
        'total_confirmed_value': totals['total_confirmed_value'],
        'total_lead_proposals': totals['total_proposals'],
        'proposal_items': proposal_items,
        'data_source_counts': data_source_counts,
        'selected_source': selected_source,
        'date_filter': date_filter,
        'date_ranges': sorted(get_date_ranges().keys()),
        'day_ranges_options': [1, 2, 3, 4, 5, 7, 15, 30],
        'selected_day_range': int(day_range) if day_range and day_range.isdigit() else None,
        'metric_filter': metric_filter,
        'proposal_group_filter': proposal_group_filter,
    }
    
    return render(request, 'admin_dashboard.html', context)


def get_date_ranges():
    """Returns a dictionary of date range options with their start and end dates"""
    now = timezone.now()
    today = now.date()
    
    return {
        'today': (today, today),
        'yesterday': (today - timedelta(days=1), today - timedelta(days=1)),
        'this_week': (today - timedelta(days=today.weekday()), today),
        'last_week': (today - timedelta(days=today.weekday() + 7), today - timedelta(days=today.weekday() + 1)),
        'this_month': (today.replace(day=1), today),
        'last_month': ((today.replace(day=1) - timedelta(days=1)).replace(day=1), 
                      today.replace(day=1) - timedelta(days=1)),
        'last_7_days': (today - timedelta(days=7), today),
        'last_30_days': (today - timedelta(days=30), today),
        'all': (None, None)  # Special case for no date filtering
    }

def apply_date_filter(queryset, date_filter):
    """Applies date filtering to a queryset based on the selected filter"""
    date_ranges = get_date_ranges()
    
    if date_filter in date_ranges and date_filter != 'all':
        start_date, end_date = date_ranges[date_filter]
        queryset = queryset.filter(
            Q(CreatedTs__date__range=(start_date, end_date)) |
            Q(ModifiedTs__date__range=(start_date, end_date))
        )
    
    return queryset

def get_proposal_groups():
    """Returns the predefined proposal grouping structure"""
    return {
        "Sponsor": ["Platinum Sponsor", "Gold Sponsor", "Strategic Sponsor", 
                   "Sectorwise Sponsor", "Support Sponsor"],
        
        "Award": ["Award", "Business Excellence Award", "Sector Wise Award"],
        "Dinner": ["Dinner with Ambassador"],
        "Delegates": ["Delegates"],
        "Incoming Delegation": ["Incoming Delegation"],
        "Outgoing Delegation": ["Outgoing Delegation"],
        "Exhibition Booth": ["Exhibition Booth"],
        "Corporate Membership": ["Corporate Membership"],
        "MoUs": ["MoUs"],
        "Joint Event": ["Joint Event", "Association MOUs", "Joint-Event MOUs"],
        "Success Story": ["Success Story"],
        "Coverpage + Story": ["Coverpage + Story"]
    }

def calculate_proposal_counts(proposals, filter_groups):
    """Calculate counts for each proposal group and subgroup"""
    groups_with_counts = {
        group_name: {
            "count": 0,
            "subgroups": {subgroup: 0 for subgroup in subgroups}
        }
        for group_name, subgroups in filter_groups.items()
    }
    
    for proposal in proposals:
        if not proposal.PersonName:
            continue
            
        for lead in proposal.LeadProposal.all():
            title = lead.LeadProposalTitle
            for group_name, subgroups in filter_groups.items():
                if title in subgroups:
                    groups_with_counts[group_name]["count"] += 1
                    groups_with_counts[group_name]["subgroups"][title] += 1
                    break
    
    return groups_with_counts

def salesperson_detail(request, user_id):
    # Get the currently logged-in user
    logged_in_user = request.user
    
    # Get the salesperson being viewed
    salesperson = get_object_or_404(UserMaster, id=user_id, IsActive=True)
    
    # Get the salesperson context data
    context = get_salesperson_context(request, salesperson)
    
    # Add the logged-in user to the context
    context['user'] = logged_in_user
    
    return render(request, 'salesperson_detail.html', context)

def get_salesperson_context(request, salesperson):
    """Shared function to get context data"""
    # Get filters from request
    filter_param = request.GET.get('filter')
    filter_title = request.GET.get('type')
    status_filter = request.GET.get('status')
    date_filter = request.GET.get('date_filter')
    time_filter = request.GET.get('time_filter')
    active_data_source = request.GET.get('data_source')
    search_query = request.GET.get('search', '')
    
    # Define base queryset with common filters
    base_qs = AlphaData.objects.filter(
        InsertedBy=salesperson,
        IsActive=True
    )
    
    # Apply data source filter early if present
    if active_data_source:
        if active_data_source == 'Unknown':
            base_qs = base_qs.filter(DataSource__isnull=True)
        else:
            base_qs = base_qs.filter(
                DataSource__DataSourceName__iexact=active_data_source
            )

    # Apply time filter if specified
    now = timezone.now()
    if time_filter:
        if time_filter == 'today':
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
            base_qs = base_qs.filter(ModifiedTs__gte=start_date)
        elif time_filter == 'last_2_days':
            start_date = now - timedelta(days=2)
            base_qs = base_qs.filter(ModifiedTs__gte=start_date)
        elif time_filter == 'last_3_days':
            start_date = now - timedelta(days=3)
            base_qs = base_qs.filter(ModifiedTs__gte=start_date)
        elif time_filter == 'last_7_days':
            start_date = now - timedelta(days=7)
            base_qs = base_qs.filter(ModifiedTs__gte=start_date)

    # Calculate TOTAL LEADS first
    total_leads = base_qs.count()

    # Annotate queryset - REMOVE 'LeadProposal' from prefetch_related
    assigned_alpha_data = base_qs.select_related('DataSource').prefetch_related(
        Prefetch(
            'assignment_set',
            queryset=Assignment.objects.prefetch_related(
                Prefetch(
                    'attend',
                    queryset=Attend.objects.select_related(
                        'Status', 'ConfirmSubStatus', 'InterestedSubStatus'
                    ).order_by('-AttendDateTime')
                )
            )
        ),
    ).annotate(
        data_source_name=Coalesce(
            F('DataSource__DataSourceName'),
            Value('Unknown'),
            output_field=CharField()
        ),
        latest_status_id=Subquery(
            Attend.objects.filter(
                Assignment__alpha_data=OuterRef('pk')
            ).order_by('-AttendDateTime').values('Status__id')[:1]
        ),
        latest_status_text=Subquery(
            Attend.objects.filter(
                Assignment__alpha_data=OuterRef('pk')
            ).order_by('-AttendDateTime').values('Status__Status')[:1]
        ),
        latest_confirm_substatus=Subquery(
            Attend.objects.filter(
                Assignment__alpha_data=OuterRef('pk')
            ).order_by('-AttendDateTime').values('ConfirmSubStatus__SubStatus')[:1],
            output_field=CharField()
        ),
        latest_interested_substatus=Subquery(
            Attend.objects.filter(
                Assignment__alpha_data=OuterRef('pk')
            ).order_by('-AttendDateTime').values('InterestedSubStatus__SubStatus')[:1],
            output_field=CharField()
        ),
        latest_confirm_value=Subquery(
            Attend.objects.filter(
                Assignment__alpha_data=OuterRef('pk')
            ).order_by('-AttendDateTime').values('ConfirmValue')[:1],
            output_field=FloatField()
        ),
    ).order_by('-ModifiedTs').distinct()

    # Apply date filter
    if date_filter:
        try:
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            assigned_alpha_data = assigned_alpha_data.filter(
                assignment__attend__AttendDateTime__date=filter_date
            )
        except ValueError:
            pass

    # Total confirm value
    total_confirm_value = sum(
        alpha.latest_confirm_value 
        for alpha in assigned_alpha_data 
        if alpha.latest_confirm_value
    )

    # Status counts
    status_counts = {
        'attempt': 0,
        'no_status': 0,
        'interested': 0,
        'confirm': 0,
        'pitch': 0,
        'call_later': 0,
        'call_not_received': 0,
        'whatsapp_done': 0,
        'mail_done': 0,
        'proposal-rejected': 0,
        'not_interested': 0
    }

    status_counts['no_status'] = base_qs.filter(
        assignment__attend__isnull=True
    ).count()
    status_counts['attempt'] = total_leads - status_counts['no_status']

    status_mapping = {
        'interested': 'interested',
        'confirm': 'confirm',
        'pitch': 'pitch',
        'call_later': 'call later',
        'call_not_received': 'call not received',
        'whatsapp_done': 'whatsapp done',
        'mail_done': 'mail done',
        'proposal-rejected': 'proposal-rejected',
        'not_interested': 'not interested'
    }

    for key, status in status_mapping.items():
        status_counts[key] = base_qs.filter(
            assignment__attend__Status__Status__iexact=status
        ).distinct().count()

    # Apply status filter
    if status_filter:
        status_filter = status_filter.lower().replace('_', ' ')
        if status_filter == 'attempt':
            assigned_alpha_data = assigned_alpha_data.filter(
                assignment__attend__isnull=False
            ).distinct()
        elif status_filter == 'no status':
            assigned_alpha_data = assigned_alpha_data.filter(
                assignment__attend__isnull=True
            ).distinct()
        else:
            assigned_alpha_data = assigned_alpha_data.filter(
                assignment__attend__Status__Status__iexact=status_filter
            ).distinct()

    # Other filters - REMOVE 'proposals' filter since relationship doesn't exist
    if filter_param == 'proposals':
        # Skip this filter since relationship doesn't exist
        pass
    elif filter_param == 'lead_value':
        # Note: AlphaData doesn't have LeadValue field in your model
        pass
    elif filter_param == 'interested':
        assigned_alpha_data = assigned_alpha_data.filter(
            assignment__attend__Status__Status__iexact='interested'
        )
    elif filter_param == 'confirm':
        assigned_alpha_data = assigned_alpha_data.filter(
            assignment__attend__Status__Status__iexact='confirm'
        )

    # Proposal type filters - REMOVE or comment out since relationship doesn't exist
    filter_groups = {
        "Sponsor": ["Platinum Sponsor", "Gold Sponsor", "Strategic Sponsor", 
                   "Sectorwise Sponsor", "Support Sponsor", "Exhibition Booth"],
        "Award": ["Award", "Business Excellence Award", "Sector Wise Award"],
        "Dinner": ["Dinner with Ambassador"],
        "Delegates": ["Delegates", "Incoming Delegation", "Outgoing Delegation"],
        "Corporate Membership": ["Corporate Membership"],
        "MoUs": ["MoUs"],
        "Joint Event": ["Joint Event", "Association MOUs", "Joint-Event MOUs"],
        "Success Story": ["Success Story"],
        "Coverpage + Story": ["Coverpage + Story"]
    }

    # REMOVE this filter since relationship doesn't exist
    # if filter_title and filter_title in filter_groups:
    #     assigned_alpha_data = assigned_alpha_data.filter(
    #         LeadProposal__LeadProposalTitle__in=filter_groups[filter_title]
    #     ).distinct()

    assigned_alpha_data = assigned_alpha_data.distinct()

    # Summary metrics
    total_lead_value = 0  # Set to 0 since AlphaData doesn't have LeadValue field
    total_proposals = 0  # Set to 0 since relationship doesn't exist

    # Attendance metrics
    assignments = Assignment.objects.filter(assign_to=salesperson, is_active=True)
    if active_data_source:
        if active_data_source == 'Unknown':
            assignments = assignments.filter(alpha_data__DataSource__isnull=True)
        else:
            assignments = assignments.filter(
                alpha_data__DataSource__DataSourceName__iexact=active_data_source
            )
    
    total_assigned = assignments.count()
    total_attended = Attend.objects.filter(Assignment__in=assignments).count()
    attendance_percentage = round((total_attended / total_assigned) * 100) if total_assigned else 0

    # Data source counts
    data_source_counts = assigned_alpha_data.values(
        'DataSource__DataSourceName'
    ).annotate(
        total_leads=Count('id')
    ).annotate(
        percentage=ExpressionWrapper(
            F('total_leads') * 100.0 / Value(total_leads) if total_leads > 0 else Value(0),
            output_field=FloatField()
        )
    ).order_by('-total_leads')

    data_source_counts = list(data_source_counts)
    for item in data_source_counts:
        if item['DataSource__DataSourceName'] is None:
            item['DataSource__DataSourceName'] = 'Unknown'
        else:
            item['DataSource__DataSourceName'] = item['DataSource__DataSourceName'].title()

    # Proposal items - empty list since relationship doesn't exist
    proposal_items = []

    transaction_type_counts = (
        base_qs
        .values('customer_transaction_type')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    transaction_type_summary = {
        'Sale': 0,
        'Rent': 0,
        'RentSale': 0,
        'Lease': 0,
        'Unspecified': 0,
    }
    for item in transaction_type_counts:
        raw_key = item['customer_transaction_type'] or 'Unspecified'
        key = 'RentSale' if raw_key == 'Rent+Sale' else raw_key
        if key in transaction_type_summary:
            transaction_type_summary[key] = item['count']
        else:
            transaction_type_summary['Unspecified'] += item['count']
    
    return {
        'salesperson': salesperson,
        'transaction_type_summary': transaction_type_summary,
        'assigned_alpha_data': assigned_alpha_data,
        'total_leads': total_leads,
        'total_lead_value': total_lead_value,
        'total_confirm_value': total_confirm_value,
        'interested_count': status_counts.get('interested', 0),
        'total_proposals': total_proposals,
        'total_assigned': total_assigned,
        'total_attended': total_attended,
        'attendance_percentage': attendance_percentage,
        'status_counts': status_counts,
        'data_source_counts': data_source_counts,
        'active_data_source': active_data_source,
        'filter_groups': filter_groups,
        'filter_title': filter_title,
        'status_filter': status_filter,
        'proposal_items': proposal_items,
        'all_proposals_count': 0,  # Set to 0 since relationship doesn't exist
        'active_filter': filter_param,
        'date_filter': date_filter,
        'time_filter': time_filter,
        'search_query': search_query,
    }


def create_saas_tenant(request):
    from core.forms import SaasTenantOnboardingForm
    from core.services.tenant_provisioning import provision_tenant
    from django.contrib import messages
    from django.db import transaction

    user = get_logged_in_user(request)
    if isinstance(user, (HttpResponseRedirect, HttpResponse)):
        if getattr(settings, 'DEBUG', False):
            user = UserMaster.objects.filter(Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin')).first()
        else:
            return user

    is_super = False
    if getattr(settings, 'DEBUG', False) or (request.user and request.user.is_superuser) or (user and (user.id == 2 or (user.UserRole and user.UserRole.RoleTitle.lower().strip() in ('super admin', 'superadmin')))):
        is_super = True

    if not is_super:
        return HttpResponseForbidden("Access denied. Super Admin privileges required.")

    if request.method == 'POST':
        form = SaasTenantOnboardingForm(request.POST, request.FILES)
        if form.is_valid():
            try:
                with transaction.atomic():
                    company = Company(
                        CompanyName=form.cleaned_data['company_name'],
                        CompanyWebsite=form.cleaned_data.get('website'),
                        CompanySector=form.cleaned_data.get('sector'),
                        CompanyContactNo=form.cleaned_data.get('contact_no'),
                        CompanyEmail=form.cleaned_data.get('company_email'),
                        CompanyAddress=form.cleaned_data.get('address'),
                        logo=form.cleaned_data.get('logo'),
                        subdomain=form.cleaned_data.get('subdomain') or None,
                        provisioning_status='Pending'
                    )
                    company.save()

                    admin_data = {
                        'username': form.cleaned_data['admin_name'].lower().replace(' ', '_'),
                        'email': form.cleaned_data['admin_email'],
                        'password': form.cleaned_data['admin_password'],
                        'mobile': form.cleaned_data.get('admin_mobile', '9999999999'),
                        'designation': 'Tenant Administrator'
                    }

                    provision_tenant(company, admin_data)
                    messages.success(request, f"Tenant '{company.CompanyName}' successfully provisioned and activated!")
                    return redirect('dashboard:superadmin_dashboard')
            except Exception as e:
                messages.error(request, f"Provisioning failed: {str(e)}")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = SaasTenantOnboardingForm()

    return render(request, 'dashboard/saas_tenant_form.html', {
        'form': form,
        'user': user,
        'title': 'Provision New SaaS Tenant Organization'
    })


def delete_saas_tenant(request, tenant_id):
    from django.contrib import messages
    from django.db import transaction

    user = get_logged_in_user(request)
    if isinstance(user, (HttpResponseRedirect, HttpResponse)):
        if getattr(settings, 'DEBUG', False):
            user = UserMaster.objects.filter(Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin')).first()
        else:
            return user

    is_super = False
    if getattr(settings, 'DEBUG', False) or (request.user and request.user.is_superuser) or (user and (user.id == 2 or (user.UserRole and user.UserRole.RoleTitle.lower().strip() in ('super admin', 'superadmin')))):
        is_super = True

    if not is_super:
        return HttpResponseForbidden("Access denied. Super Admin privileges required.")

    if request.method == 'POST':
        company = get_object_or_404(Company, pk=tenant_id)

        # Safeguard: Do not delete if it's the primary platform organization when it's the only remaining one
        if company.id == 1 and Company.objects.count() == 1:
            messages.error(request, "Cannot delete the primary platform organization when it is the only remaining organization.")
            return redirect('dashboard:superadmin_dashboard')

        try:
            with transaction.atomic():
                comp_name, comp_id = _purge_and_delete_company(company)
                messages.success(request, f"Organization '{comp_name}' (ID: #{comp_id}) and all associated tenant data were permanently deleted.")
        except Exception as e:
            messages.error(request, f"Failed to delete organization '{company.CompanyName}': {str(e)}")

    return redirect('dashboard:superadmin_dashboard')


def delete_bulk_saas_tenants(request):
    from django.contrib import messages
    from django.db import transaction

    user = get_logged_in_user(request)
    if isinstance(user, (HttpResponseRedirect, HttpResponse)):
        if getattr(settings, 'DEBUG', False):
            user = UserMaster.objects.filter(Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin')).first()
        else:
            return user

    is_super = False
    if getattr(settings, 'DEBUG', False) or (request.user and request.user.is_superuser) or (user and (user.id == 2 or (user.UserRole and user.UserRole.RoleTitle.lower().strip() in ('super admin', 'superadmin')))):
        is_super = True

    if not is_super:
        return HttpResponseForbidden("Access denied. Super Admin privileges required.")

    if request.method == 'POST':
        tenant_ids = request.POST.getlist('tenant_ids')
        if not tenant_ids:
            raw_ids = request.POST.get('tenant_ids_str', '')
            if raw_ids:
                tenant_ids = [tid.strip() for tid in raw_ids.split(',') if tid.strip()]

        if not tenant_ids:
            messages.warning(request, "No organizations were selected for deletion.")
            return redirect('dashboard:superadmin_dashboard')

        deleted_count = 0
        failed_count = 0

        for tid in tenant_ids:
            try:
                company = Company.objects.filter(pk=tid).first()
                if not company:
                    continue
                if company.id == 1 and Company.objects.count() == 1:
                    messages.error(request, "Skipped deleting Primary Organization (ID #1) as it is the only active platform tenant.")
                    failed_count += 1
                    continue

                with transaction.atomic():
                    _purge_and_delete_company(company)
                    deleted_count += 1
            except Exception as e:
                failed_count += 1

        if deleted_count > 0:
            messages.success(request, f"Successfully deleted {deleted_count} organization(s) and purged all associated tenant data.")
        if failed_count > 0 and deleted_count == 0:
            messages.error(request, "Failed to delete selected organization(s).")

    return redirect('dashboard:superadmin_dashboard')


def _purge_and_delete_company(company):
    from core.models import UserMaster, Property, AlphaData, DirectEnquiry, Campaign, DataSource, ImportTrack, Assignment
    from dashboard.models import DashboardStats

    # 1. Properties & Media
    Property.objects.filter(company=company).delete()

    # 2. Leads & Direct Enquiries
    AlphaData.objects.filter(company=company).delete()
    DirectEnquiry.objects.filter(company=company).delete()

    # 3. Campaigns, DataSources, ImportTracks, Assignments, Stats
    Campaign.objects.filter(company=company).delete()
    DataSource.objects.filter(company=company).delete()
    ImportTrack.objects.filter(company=company).delete()
    Assignment.objects.filter(company=company).delete()
    DashboardStats.objects.filter(company=company).delete()

    # 4. Rental Renewals if present
    try:
        from rental.models import RentalRenewal
        RentalRenewal.objects.filter(company=company).delete()
    except Exception:
        pass

    # 5. Safeguard superadmins from being deleted (clear company reference)
    superadmins = UserMaster.objects.filter(company=company).filter(
        Q(id=2) | Q(UserRole__RoleTitle__iexact='Super Admin') | Q(UserRole__RoleTitle__iexact='superadmin')
    )
    for sa in superadmins:
        sa.company = None
        sa.save(update_fields=['company'])

    # 6. Delete remaining regular tenant users
    UserMaster.objects.filter(company=company).delete()

    # 7. Delete company
    c_name = company.CompanyName
    c_id = company.id
    company.delete()
    return c_name, c_id



