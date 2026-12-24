from django.shortcuts import render, redirect, get_object_or_404
from .models import UtilityFileUpload, RawData, Segment, Subsegment, Designation, City, State, Country
from .forms import UtilityFileUploadForm
from core.models import UserMaster, Topic, Campaign
import pandas as pd
import os
from django.db import transaction
from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView
from .models import RawData, UtilityFileUpload
from django.views.generic import ListView, DetailView
from .models import RawData, UtilityFileUpload
from django.core.paginator import Paginator
from .forms import AlphaDataForm 
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView
from django.views import View
from django.db.models import Q
from core.models import AlphaData
from .models import RawData, RawDataAlphaDataLink
from .forms import RawDataFilterForm
from core.forms import AlphaDataForm
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db import IntegrityError
from django.contrib.auth.mixins import LoginRequiredMixin
from core.models import AlphaData, Topic, DataSource, Campaign
from rawdata.models import RawData, RawDataAlphaDataLink
from core.forms import AlphaDataForm

class RawDataListView(ListView):
    model = RawData
    template_name = 'raw/rawdata_list.html'
    context_object_name = 'raw_data_list'
    paginate_by = 25
    
    def get_queryset(self):
        queryset = RawData.objects.all().select_related(
            'CompanyCity', 'CompanyState', 'CompanyCountry',
            'PersonCity', 'PersonState', 'PersonCountry', 'PersonDesignation'
        )
        
        form = RawDataFilterForm(self.request.GET)
        if form.is_valid():
            if form.cleaned_data['company_name']:
                queryset = queryset.filter(
                    CompanyName__icontains=form.cleaned_data['company_name'])
            if form.cleaned_data['person_name']:
                queryset = queryset.filter(
                    PersonName__icontains=form.cleaned_data['person_name'])
            if form.cleaned_data['email']:
                queryset = queryset.filter(
                    Q(PersonEmailID1__icontains=form.cleaned_data['email']) |
                    Q(PersonEmailID2__icontains=form.cleaned_data['email']))
            if form.cleaned_data['processed']:
                queryset = queryset.filter(is_processed=True)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = RawDataFilterForm(self.request.GET)
        return context

class RawDataDetailView(DetailView):
    model = RawData
    template_name = 'raw/rawdata_detail.html'
    context_object_name = 'raw_data'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['linked_alpha_data'] = self.object.alpha_data_records.all().select_related(
            'SourcePerson', 'SourceCompany', 'Topic', 'DataSource', 'Campaign'
        )
        return context

from django.core.exceptions import ValidationError

class AlphaDataFromRawCreateView(View):
    template_name = 'raw/alpha_from_raw_form.html'

    def get_initial_data(self, raw_data):
        """Prepare initial data for the form from raw_data"""
        initial = {
            'CompanyName': raw_data.CompanyName,
            'CompanyWebsite': raw_data.CompanyWebsite,
            'PersonName': raw_data.PersonName,
            'PersonContactNumber1': raw_data.PersonContact1,
            'PersonContactNumber2': raw_data.PersonContact2,
            'PersonEmailId': raw_data.PersonEmailID1,
            'PersonEmailId2': raw_data.PersonEmailID2,
            'PersonCity': raw_data.PersonCity.Name if raw_data.PersonCity else '',
            'State': raw_data.PersonState.Name if raw_data.PersonState else '',
            'Country': raw_data.PersonCountry.Name if raw_data.PersonCountry else '',
            'Desingnation': raw_data.PersonDesignation.Title if raw_data.PersonDesignation else '',
            'Topic': Topic.objects.filter(TopicTitle='Business Conclave').first(),
            'DataSource': DataSource.objects.filter(DataSourceName='self lead').first(),
            'Campaign': Campaign.objects.filter(CampaignTitle='India Africa Business Conclave (Edition 3)').first(),
        }
        return initial

    def get(self, request, raw_data_id):
        raw_data = get_object_or_404(RawData, pk=raw_data_id)
        initial_data = self.get_initial_data(raw_data)
        form = AlphaDataForm(initial=initial_data)
        
        # Check for existing records
        existing = self.check_existing_records(raw_data)
        if existing:
            for record in existing:
                if record['type'] == 'email':
                    messages.error(request, f"Email '{record['value']}' already exists in record ID: {record['records'].first().id}")
                elif record['type'] == 'phone':
                    messages.error(request, f"Phone '{record['value']}' already exists in record ID: {record['records'].first().id}")
        
        return render(request, self.template_name, {
            'form': form,
            'raw_data': raw_data,
            'existing_records': existing,
        })

    def post(self, request, raw_data_id):
        raw_data = get_object_or_404(RawData, pk=raw_data_id)
        form = AlphaDataForm(request.POST)
        
        # First check for existing records
        existing = self.check_existing_records(raw_data)
        if existing:
            for record in existing:
                if record['type'] == 'email':
                    messages.error(request, f"Email '{record['value']}' already exists in record ID: {record['records'].first().id}")
                elif record['type'] == 'phone':
                    messages.error(request, f"Phone '{record['value']}' already exists in record ID: {record['records'].first().id}")
            
            return render(request, self.template_name, {
                'form': form,
                'raw_data': raw_data,
                'existing_records': existing,
            })
        
        # Only proceed if no duplicates exist
        if form.is_valid():
            return self.process_valid_form(form, raw_data, request)
        
        return render(request, self.template_name, {
            'form': form,
            'raw_data': raw_data,
            'existing_records': None,
        })

    def check_existing_records(self, raw_data):
        """Check for existing AlphaData with same email or phone"""
        existing = []
        
        if raw_data.PersonEmailID1:
            email_matches = AlphaData.objects.filter(PersonEmailId=raw_data.PersonEmailID1)
            if email_matches.exists():
                existing.append({
                    'type': 'email',
                    'value': raw_data.PersonEmailID1,
                    'records': email_matches
                })
        
        if raw_data.PersonContact1:
            phone_matches = AlphaData.objects.filter(PersonContactNumber1=raw_data.PersonContact1)
            if phone_matches.exists():
                existing.append({
                    'type': 'phone',
                    'value': raw_data.PersonContact1,
                    'records': phone_matches
                })
        
        return existing if existing else None

    def process_valid_form(self, form, raw_data, request):
        """Process the form when it's valid and no duplicates exist"""
        try:
            with transaction.atomic():
                alpha_data = form.save(commit=False)
                
                if request.user.is_authenticated and hasattr(request.user, 'usermaster'):
                    alpha_data.CreatedBy = request.user.usermaster
                    alpha_data.ModifiedBy = request.user.usermaster
                    alpha_data.InsertedBy = request.user.usermaster
                
                alpha_data.save()
                form.save_m2m()
                
                RawDataAlphaDataLink.objects.create(
                    raw_data=raw_data,
                    alpha_data=alpha_data
                )
                
                messages.success(request, "AlphaData created successfully!")
                return redirect('raw:rawdata-detail', pk=raw_data.id)
                
        except Exception as e:
            messages.error(request, f"Error creating record: {str(e)}")
            return render(request, self.template_name, {
                'form': form,
                'raw_data': raw_data,
            })
        
        

def link_alpha_to_raw(request):
    if request.method == 'POST':
        raw_data_id = request.POST.get('raw_data_id')
        alpha_data_id = request.POST.get('alpha_data_id')
        
        if raw_data_id and alpha_data_id:
            raw_data = get_object_or_404(RawData, pk=raw_data_id)
            alpha_data = get_object_or_404(AlphaData, pk=alpha_data_id)
            
            RawDataAlphaDataLink.objects.get_or_create(
                raw_data=raw_data,
                alpha_data=alpha_data
            )
            
            return JsonResponse({'success': True})
    
    return JsonResponse({'success': False}, status=400)

def salesmanagerandmssociationchamberdata_list(request):
    rawdata_list = RawData.objects.all().order_by('-LastModifiedTS')
    paginator = Paginator(rawdata_list, 20)  # Show 20 items per page
    
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'rawdata_list': page_obj,
        'page_obj': page_obj,  # For template pagination
    }
    return render(request, 'raw/salesmanagerandmssociationchamberdata_list.html', context)
def salesmanagerandmssociationchamberdata_detail(request, pk):
    rawdata = get_object_or_404(RawData, pk=pk)
    
    # Get related AlphaData records
    alpha_data_list = AlphaData.objects.filter(SourceCompany=rawdata.CompanyProfile) if hasattr(rawdata, 'CompanyProfile') else []
    
    # Get uploaded files
    uploaded_files = UtilityFileUpload.objects.filter(id=rawdata.UtilityFileUpload.id) if rawdata.UtilityFileUpload else None
    
    # Handle AlphaData form submission
    if request.method == 'POST' and 'alpha_data_submit' in request.POST:
        form = AlphaDataForm(request.POST)
        if form.is_valid():
            alpha_data = form.save(commit=False)
            if hasattr(rawdata, 'CompanyProfile'):
                alpha_data.SourceCompany = rawdata.CompanyProfile
            alpha_data.save()
            messages.success(request, 'Contact added successfully!')
            return redirect('raw:salesmanagerandmssociationchamberdata_detail', pk=pk)
    else:
        # Pre-fill company information from rawdata
        initial_data = {
            'CompanyName': rawdata.CompanyName,
            'CompanyWebsite': rawdata.CompanyWebsite,
            'PersonCity': rawdata.PersonCity.Name if rawdata.PersonCity else '',
            'State': rawdata.PersonState.Name if rawdata.PersonState else '',
            'Country': rawdata.PersonCountry.Name if rawdata.PersonCountry else '',
        }
        form = AlphaDataForm(initial=initial_data)
    
    context = {
        'rawdata': rawdata,
        'chamber': rawdata,
        'alpha_data_list': alpha_data_list,
        'uploaded_files': uploaded_files,
        'alpha_data_form': form,  # Pass the form to template
    }
    return render(request, 'raw/salesmanagerandmssociationchamberdata_detail.html', context)   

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

    return render(request, "raw/success.html", context)


# Helper: Get logged-in user from session
def get_logged_in_user(request):
    user_email = request.session.get('user_email')
    if not user_email:
        return redirect('core:login')
    try:
        user = UserMaster.objects.get(Email=user_email)
        return user
    except UserMaster.DoesNotExist:
        request.session.flush()
        return redirect('core:login')

# Helper: Get or create related foreign key instances
def get_or_create_related(model, **kwargs):
    obj, _ = model.objects.get_or_create(**kwargs)
    return obj

# View: List all uploaded utility files
def utility_file_upload_list(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    files = UtilityFileUpload.objects.all().order_by('-UploadedTS')
    return render(request, 'raw/utilityfileupload_list.html', {'files': files, 'user': user})

# View: Add new utility file upload and process it
@transaction.atomic
def utility_file_upload_add(request):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    form = UtilityFileUploadForm(request.POST or None, request.FILES or None)
    
    if form.is_valid():
        try:
            with transaction.atomic():  # Start transaction
                # Save the upload record first
                upload = form.save(commit=False)
                upload.UploadedBy = user
                upload.DataSourceFrom = user
                upload.save()

                # Get the file from memory, not disk (more reliable)
                file = request.FILES['FileName']
                ext = os.path.splitext(file.name)[1].lower()

                # Read file directly from memory
                if ext == '.csv':
                    df = pd.read_csv(file)
                elif ext in ['.xlsx', '.xls']:
                    df = pd.read_excel(file)
                else:
                    raise ValueError("Unsupported file format")

                # Convert all column names to match model fields
                df.columns = df.columns.str.strip()
                
                # Convert numeric columns to proper strings
                numeric_cols = ['PersonContact1', 'PersonContact2', 'CompanyPinZip', 'PersonPinZip']
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = df[col].apply(lambda x: str(int(x)) if pd.notna(x) and not isinstance(x, str) else x)
                
                # Process each row
                for _, row in df.iterrows():
                    try:
                        # Process Company Location
                        company_country_name = str(row.get('CompanyCountry', '')).strip()
                        company_state_name = str(row.get('CompanyState', '')).strip()
                        company_city_name = str(row.get('CompanyCity', '')).strip()
                        
                        country = get_or_create_related(Country, Name=company_country_name) if company_country_name else None
                        state = get_or_create_related(State, Name=company_state_name, Country=country) if company_state_name and country else None
                        city = get_or_create_related(City, Name=company_city_name, State=state) if company_city_name and state else None

                        # Process Person Location
                        person_country_name = str(row.get('PersonCountry', '')).strip()
                        person_state_name = str(row.get('PersonState', '')).strip()
                        person_city_name = str(row.get('PersonCity', '')).strip()
                        
                        person_country = get_or_create_related(Country, Name=person_country_name) if person_country_name else None
                        person_state = get_or_create_related(State, Name=person_state_name, Country=person_country) if person_state_name and person_country else None
                        person_city = get_or_create_related(City, Name=person_city_name, State=person_state) if person_city_name and person_state else None

                        # Process Designation
                        designation_name = str(row.get('PersonDesignation', '')).strip()
                        designation = get_or_create_related(Designation, Title=designation_name, Level=2) if designation_name else None

                        # Create RawData instance
                        raw = RawData.objects.create(
                            UtilityFileUpload=upload,
                            RawDataSource=upload.RawDataSource,
                            RowDataSourceDetails=upload.RowDataSourceDetails,
                            CompanyName=row.get('CompanyName'),
                            CompanyWebsite=row.get('CompanyWebsite'),
                            CompanyAddress=row.get('CompanyAddress'),
                            CompanyCity=city,
                            CompanyState=state,
                            CompanyCountry=country,
                            CompanyPinZip=str(row.get('CompanyPinZip', '')).strip(),
                            PersonName=row.get('PersonName'),
                            PersonDesignation=designation,
                            PersonContact1=str(row.get('PersonContact1', '')).strip(),
                            PersonContact2=str(row.get('PersonContact2', '')).strip(),
                            PersonEmailID1=row.get('PersonEmailID1'),
                            PersonEmailID2=row.get('PersonEmailID2'),
                            PersonAddress=row.get('PersonAddress'),
                            PersonCity=person_city,
                            PersonState=person_state,
                            PersonCountry=person_country,
                            PersonPinZip=str(row.get('PersonPinZip', '')).strip(),
                            IsSegmentMapped=False,
                            IsDesignationMapped=bool(designation),
                            IsSpamedData=False,
                            LastModifiedBy=user
                        )

                        # Process Segment and Subsegment (M2M fields)
                        segment_name = str(row.get('CompanySegment', '')).strip()
                        subsegment_name = str(row.get('CompanySubsegment', '')).strip()
                        
                        if segment_name:
                            segment = get_or_create_related(Segment, SegmentTitle=segment_name)
                            raw.CompanySegment.add(segment)
                            
                            if subsegment_name:
                                subsegment = get_or_create_related(Subsegment, 
                                                               SubsegmentTitle=subsegment_name, 
                                                               Segment=segment)
                                raw.CompanySubsegment.add(subsegment)

                    except Exception as e:
                        print(f"Error processing row {_}: {str(e)}")
                        continue

                return redirect('raw:success', 'utilityfileupload_list')

        except Exception as e:
            print(f"Error processing file: {str(e)}")
            error_msg = f"Error processing file: {str(e)}"
            if hasattr(e, 'args') and e.args:
                error_msg += f" - Details: {e.args[0]}"
            return render(request, 'raw/utilityfileupload_form.html', {
                'form': form,
                'error': error_msg,
                'user': user
            })

    return render(request, 'raw/utilityfileupload_form.html', {
        'form': form, 
        'is_edit': False, 
        'user': user
    })
    
    
    
def utility_file_upload_view(request, pk):
    user = get_logged_in_user(request)
    if not isinstance(user, UserMaster):
        return user

    instance = get_object_or_404(UtilityFileUpload, pk=pk)
    form = UtilityFileUploadForm(instance=instance)

    # Set all fields to read-only
    for field in form.fields.values():
        field.widget.attrs['readonly'] = True
        field.widget.attrs['disabled'] = True

    # Load XLSX content
    file_data = None
    try:
        file_path = instance.FileName.path
        ext = os.path.splitext(file_path)[1].lower()

        if ext == '.csv':
            file_data = pd.read_csv(file_path).head(50).to_dict(orient='records')
        elif ext in ['.xlsx', '.xls']:
            file_data = pd.read_excel(file_path).head(50).to_dict(orient='records')
    except Exception as e:
        print(f"⚠️ Error reading file: {str(e)}")

    # Get RawData linked to this upload
    raw_data_list = RawData.objects.filter(UtilityFileUpload=instance).select_related(
        'CompanyCountry', 'CompanyState', 'CompanyCity',
        'PersonCountry', 'PersonState', 'PersonCity',
        'PersonDesignation'
    ).prefetch_related('CompanySegment', 'CompanySubsegment')[:100]

    return render(request, 'raw/utilityfileupload_form.html', {
        'form': form,
        'is_view': True,
        'user': user,
        'file_data': file_data,
        'raw_data_list': raw_data_list
    })

from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import transaction
from rawdata.models import RawData
from core.models import AlphaData, UserMaster, DataSource
from django.core.exceptions import ObjectDoesNotExist

def rawdata_list(request):
    rawdata = RawData.objects.all()
    user = get_logged_in_user(request)
    # Get session messages
    success_count = request.session.pop('success_count', None)
    skipped_contacts = request.session.pop('skipped_contacts', [])
    skipped_emails = request.session.pop('skipped_emails', [])

    context = {
         'user': user,
        'rawdata': rawdata,
        'success_count': success_count,
        'skipped_contacts': skipped_contacts,
        'skipped_emails': skipped_emails,
    }
    return render(request, 'raw/rawdata_list.html', context)


def move_rawdata_to_alphadata(request):
    if request.method == 'POST':
        ids = request.POST.getlist('selected_ids')
        skipped_contacts = []
        skipped_emails = []
        success_count = 0

        for raw_id in ids:
            try:
                raw = RawData.objects.get(id=raw_id)

                phone = raw.PersonContact1
                email = raw.PersonEmailID1

                phone_exists = AlphaData.objects.filter(PersonContactNumber1=phone).exists() if phone else False
                email_exists = AlphaData.objects.filter(PersonEmailId=email).exists() if email else False

                if phone_exists or email_exists:
                    if phone_exists:
                        skipped_contacts.append(phone)
                    if email_exists:
                        skipped_emails.append(email)
                    continue

                # Map RawDataSource to DataSource by name (adjust 'name' field if different)
                data_source = None
                if raw.RawDataSource:
                    data_source = DataSource.objects.filter(DataSourceName=raw.RawDataSource.SourceTitle).first()
                with transaction.atomic():
                    AlphaData.objects.create(
                        CompanyName=raw.CompanyName,
                        CompanyWebsite=raw.CompanyWebsite,
                        PersonName=raw.PersonName,
                        PersonContactNumber1=phone,
                        PersonContactNumber2=raw.PersonContact2,
                        PersonEmailId=email,
                        PersonCity=raw.PersonCity.Name if raw.PersonCity else "",
                        Desingnation=raw.PersonDesignation.Title if raw.PersonDesignation else "",
                        DataSource=data_source,
                        ImportTrack=None,
                        Campaign=None,
                        CreatedBy=request.user.usermaster if hasattr(request.user, 'usermaster') else None,
                        ModifiedBy=request.user.usermaster if hasattr(request.user, 'usermaster') else None,
                        InsertedBy=request.user.usermaster if hasattr(request.user, 'usermaster') else None,
                        IsActive=True
                    )
                    raw.delete()
                    success_count += 1
            except RawData.DoesNotExist:
                continue

        # Store messages in session
        request.session['success_count'] = success_count
        request.session['skipped_contacts'] = skipped_contacts
        request.session['skipped_emails'] = skipped_emails

    return redirect('raw:rawdata_list')

