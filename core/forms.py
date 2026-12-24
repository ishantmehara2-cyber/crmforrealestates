from .models import (Assignment,  RoleMaster, ImportTrack, AssignmentHistory,  SectorMaster,
DirectEnquiry, UserMaster, Topic, DataSource, Campaign, AlphaData, Attend, SubStatusMaster, Property,Company,Amenity,PropertyMedia)
from django.forms import ModelForm,ModelMultipleChoiceField, CheckboxSelectMultiple
from django import forms

class AlphaDataForm1(forms.ModelForm):
    class Meta:
        model = AlphaData
        fields = [
            "DataSource", "customer_name", "customer_email", "customer_mobile"
        ]
        widgets = {
            "DataSource": forms.Select(attrs={"class": "form-control form-control-sm"}),
            "customer_name": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Enter customer name"}),
            "customer_email": forms.EmailInput(attrs={"class": "form-control form-control-sm", "placeholder": "Enter email"}),
            "customer_mobile": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Enter mobile number"}),
        }


class AddPersonForm(forms.ModelForm):
    # For Real Estate CRM - Add new person/contact
    class Meta:
        model = AlphaData
        fields = [
            'DataSource', 'customer_name', 'customer_email', 
            'customer_mobile', 'company', 'property'
        ]
        widgets = {
            'DataSource': forms.Select(attrs={'class': 'form-select'}),
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control form-control-sm', 
                'placeholder': 'Customer Name'
            }),
            'customer_email': forms.EmailInput(attrs={
                'class': 'form-control form-control-sm', 
                'placeholder': 'Email Address'
            }),
            'customer_mobile': forms.TextInput(attrs={
                'class': 'form-control form-control-sm', 
                'placeholder': 'Mobile Number'
            }),
            'company': forms.Select(attrs={'class': 'form-select'}),
            'property': forms.Select(attrs={'class': 'form-select'}),
            'property_unit': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make required fields
        self.fields['customer_name'].required = True
        self.fields['customer_mobile'].required = True
        self.fields['DataSource'].required = True

# forms.py
class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['CompanyName', 'CompanyWebsite', 'CompanySector']
        widgets = {
            'CompanyName': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'CompanyWebsite': forms.URLInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'https://example.com'}),
            'CompanySector': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'e.g., Real Estate, Technology'}),
        }

class TenantWebsiteSettingsForm(forms.ModelForm):
    website_template = forms.ChoiceField(
        choices=[
            ('template_1', 'Template 1 - Classic Luxury (Default)'),
            ('template_2', 'Template 2 - Modern Minimalist'),
            ('template_3', 'Template 3 - Architectural Dark'),
        ],
        widget=forms.Select(attrs={'class': 'form-select form-select-lg fw-bold'}),
        required=False,
        initial='template_1'
    )
    whatsapp_no = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 919082641411'}),
        label="WhatsApp Contact Number"
    )

    class Meta:
        model = Company
        fields = [
            'CompanyName',
            'CompanyContactNo',
            'CompanyEmail',
            'CompanyAddress',
            'CompanyWebsite',
            'about_text',
            'primary_color',
            'secondary_color',
            'logo',
        ]
        widgets = {
            'CompanyName': forms.TextInput(attrs={'class': 'form-control', 'required': 'required'}),
            'CompanyContactNo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 90826 41411'}),
            'CompanyEmail': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'contact@company.com'}),
            'CompanyAddress': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Office Address'}),
            'CompanyWebsite': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://www.yourcompany.com'}),
            'about_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Write about your real estate company...'}),
            'primary_color': forms.TextInput(attrs={'type': 'color', 'class': 'form-control form-control-color'}),
            'secondary_color': forms.TextInput(attrs={'type': 'color', 'class': 'form-control form-control-color'}),
            'logo': forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['website_template'].initial = self.instance.website_template
            self.fields['whatsapp_no'].initial = self.instance.CompanyContactNo

    def clean(self):
        cleaned_data = super().clean()
        tpl = self.data.get('website_template')
        if tpl in ['template_1', 'template_2', 'template_3']:
            cleaned_data['website_template'] = tpl
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        tpl = self.cleaned_data.get('website_template') or self.data.get('website_template')
        if tpl in ['template_1', 'template_2', 'template_3']:
            instance.website_template = tpl

        wa = self.cleaned_data.get('whatsapp_no') or self.data.get('whatsapp_no')
        if wa:
            instance.CompanyContactNo = wa

        if commit:
            instance.save()
        return instance

class AlphaDataForm(forms.ModelForm):
    class Meta:
        model = AlphaData
        fields = [
            'DataSource', 'customer_name', 'customer_email', 
            'customer_mobile'  # Removed 'customer_phone'
        ]
        widgets = {
            'DataSource': forms.Select(attrs={'class': 'form-select'}),
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control form-control-sm', 
                'placeholder': 'Customer Name'
            }),
            'customer_email': forms.EmailInput(attrs={
                'class': 'form-control form-control-sm', 
                'placeholder': 'Email Address'
            }),
            'customer_mobile': forms.TextInput(attrs={
                'class': 'form-control form-control-sm', 
                'placeholder': 'Mobile Number'
            }),
            # Removed 'customer_phone' widget
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if 'class' not in field.widget.attrs:
                if isinstance(field.widget, forms.Select):
                    field.widget.attrs['class'] = 'form-select'
                else:
                    field.widget.attrs['class'] = 'form-control form-control-sm'
            
            # Make customer_email not required (mobile is required)
            if field_name == 'customer_email':
                field.required = False
        
        # Set required fields
        self.fields['customer_name'].required = True
        self.fields['customer_mobile'].required = True

class AlphaDataUpdateForm(forms.ModelForm):
    class Meta:
        model = AlphaData
        fields = []  # No fields to update in the simplified model
        
    # Since you removed LeadValue and LeadProposal fields, this form is empty
    # You can remove it or keep it for future use

class AssignSelectionForm(forms.Form):
    topic = forms.ModelChoiceField(queryset=Topic.objects.filter(IsActive=True))
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.none())  # dynamically loaded
    assign_to = forms.ModelChoiceField(queryset=UserMaster.objects.filter(IsActive=True))

# forms.py - Updated DirectEnquiryForm
from django import forms
from .models import DirectEnquiry, DataSource

from django import forms
from .models import DirectEnquiry, DataSource, Company, Property

# forms.py
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import DirectEnquiry, Company, Property, DataSource, AlphaData, Assignment, StatusMaster, Attend
import re

class DirectEnquiryForm(forms.ModelForm):
    """Form for creating and editing Direct Enquiries with property reservation"""
    
    # Customer Information Fields
    customer_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-sm',
            'placeholder': 'Customer Full Name',
            'required': True,
            'id': 'id_customer_name'
        }),
        label="Customer Name *",
        help_text="Full legal name of the customer"
    )
    
    customer_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control form-control-sm',
            'placeholder': 'customer@example.com',
            'id': 'id_customer_email'
        }),
        label="Email Address",
        help_text="Optional contact email"
    )
    
    customer_mobile = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-sm',
            'placeholder': 'Mobile Number',
            'required': True,
            'id': 'id_customer_mobile'
        }),
        label="Mobile Number *",
        help_text="10-digit mobile number"
    )
    
    # Data Source Field
    DataSource = forms.ModelChoiceField(
        queryset=DataSource.objects.filter(IsActive=True),
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'id_DataSource',
            'required': True
        }),
        label="Data Source *",
        help_text="Where did this lead come from?",
        empty_label="Select Data Source"
    )
    
    # Company Field
    company = forms.ModelChoiceField(
        queryset=Company.objects.none(),  # Initially empty, will be set in __init__
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'id_company',
            'data-placeholder': 'Select Company'
        }),
        label="Company",
        help_text="Select company to see available properties",
        empty_label="Select Company"
    )
    
    # Property Field (will show only available properties based on selected company)
    property = forms.ModelChoiceField(
        queryset=Property.objects.none(),  # Initially empty
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'id_property',
            'disabled': True
        }),
        label="Property",
        help_text="Only available properties will be shown",
        empty_label="Select Property (optional)"
    )
    
    customer_budget = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control form-control-sm',
            'placeholder': 'Customer Budget'
        }),
        label="Customer Budget"
    )

    PREFERENCE_CHOICES = [
        ('Residential', 'Residential'),
        ('Commercial', 'Commercial'),
        ('Other', 'Other'),
    ]

    preference = forms.ChoiceField(
        required=False,
        choices=PREFERENCE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select form-select-sm',
            'id': 'id_preference'
        }),
        label="Preference"
    )

    other_preference = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-sm',
            'placeholder': 'Specify other preference',
            'id': 'id_other_preference'
        }),
        label="Other Preference"
    )

    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control form-control-sm',
            'rows': 3,
            'placeholder': 'Remarks'
        }),
        label="Remarks"
    )    
    
    class Meta:
        model = DirectEnquiry
        # Note: property_field is the actual field in model, we'll handle it via custom field
        fields = ['DataSource', 'customer_name', 'customer_email', 'customer_mobile', 'company','customer_budget','preference','other_preference','transaction_type','remarks']
        widgets = {
            'property_field': forms.HiddenInput(),  # Hidden field for model mapping
            'transaction_type': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Get request from kwargs if available (for user context)
        self.request = kwargs.pop('request', None)
        
        # Set company queryset
        self.fields['company'].queryset = Company.objects.filter(IsActive=True).order_by('CompanyName')
        
        # Initialize property field
        self.fields['property'].queryset = Property.objects.none()
        
        # If editing existing enquiry
        if self.instance and self.instance.pk:
            # Set company initial value
            if self.instance.company:
                self.fields['company'].initial = self.instance.company
            
            # Set property initial value
            if self.instance.property_field:
                self.fields['property'].initial = self.instance.property_field
                
                # For editing, show the current property even if not available
                # Also show available properties for the company
                company = self.instance.company
                if company:
                    # Get current property and available properties
                    current_property = self.instance.property_field
                    available_properties = Property.objects.filter(
                        company=company,
                        IsActive=True,
                        availability_status='available'
                    )
                    
                    # Combine: current property + available properties
                    from django.db.models import Q
                    combined_queryset = Property.objects.filter(
                        Q(id=current_property.id) | Q(availability_status='available'),
                        company=company,
                        IsActive=True
                    ).distinct().order_by('property_name')
                    
                    self.fields['property'].queryset = combined_queryset
                else:
                    # If no company, only show the current property
                    self.fields['property'].queryset = Property.objects.filter(
                        id=self.instance.property_field.id
                    )
            else:
                # No property selected, set queryset based on company
                if self.instance.company:
                    self.fields['property'].queryset = Property.objects.filter(
                        company=self.instance.company,
                        IsActive=True,
                        availability_status='available'
                    ).order_by('property_name')
        
        # If form is being submitted (POST data)
        if 'company' in self.data and self.data['company']:
            try:
                company_id = int(self.data['company'])
                company = Company.objects.get(id=company_id)
                
                # Check if this is an edit or new enquiry
                if self.instance and self.instance.pk:
                    # For editing
                    if self.instance.property_field:
                        # Show current property + available properties
                        current_property = self.instance.property_field
                        from django.db.models import Q
                        self.fields['property'].queryset = Property.objects.filter(
                            Q(id=current_property.id) | Q(availability_status='available'),
                            company=company,
                            IsActive=True
                        ).distinct().order_by('property_name')
                    else:
                        # No current property, show only available
                        self.fields['property'].queryset = Property.objects.filter(
                            company=company,
                            IsActive=True,
                            availability_status='available'
                        ).order_by('property_name')
                else:
                    # For new enquiry - only available properties
                    self.fields['property'].queryset = Property.objects.filter(
                        company=company,
                        IsActive=True,
                        availability_status='available'
                    ).order_by('property_name')
                
                # Enable property dropdown
                self.fields['property'].widget.attrs['disabled'] = False
                
            except (ValueError, TypeError, Company.DoesNotExist):
                # Invalid company ID, keep property dropdown disabled
                self.fields['property'].queryset = Property.objects.none()
                self.fields['property'].widget.attrs['disabled'] = True
        elif self.instance and self.instance.company:
            # Initial load for edit with company
            company = self.instance.company
            if self.instance.property_field:
                # Show current property + available properties
                current_property = self.instance.property_field
                from django.db.models import Q
                self.fields['property'].queryset = Property.objects.filter(
                    Q(id=current_property.id) | Q(availability_status='available'),
                    company=company,
                    IsActive=True
                ).distinct().order_by('property_name')
            else:
                # Only available properties
                self.fields['property'].queryset = Property.objects.filter(
                    company=company,
                    IsActive=True,
                    availability_status='available'
                ).order_by('property_name')
            
            # Enable property dropdown
            self.fields['property'].widget.attrs['disabled'] = False
    
    def clean_customer_mobile(self):
        """Validate and clean mobile number"""
        mobile = self.cleaned_data.get('customer_mobile')
        
        if not mobile:
            raise ValidationError("Mobile number is required")
        
        # Remove all non-digit characters
        mobile = re.sub(r'\D', '', mobile)
        
        # Check if it's 10 digits
        if len(mobile) != 10:
            raise ValidationError("Mobile number must be 10 digits")
        
        # Check if it's all digits
        if not mobile.isdigit():
            raise ValidationError("Mobile number must contain only digits")
        
        return mobile
    
    def clean_customer_email(self):
        """Validate and clean email"""
        email = self.cleaned_data.get('customer_email')
        
        if email:
            email = email.strip().lower()
            # Basic email validation
            if '@' not in email or '.' not in email.split('@')[-1]:
                raise ValidationError("Enter a valid email address")
        
        return email
    
    def clean(self):
        """Additional cross-field validation"""
        cleaned_data = super().clean()
        
        # Get form data
        company = cleaned_data.get('company')
        property_obj = cleaned_data.get('property')
        mobile = cleaned_data.get('customer_mobile')
        
        # 1. Validate company-property relationship
        if property_obj and company:
            if property_obj.company != company:
                raise ValidationError({
                    'property': f"Selected property does not belong to {company.CompanyName}"
                })
        
        # 2. Check if property is available (for new enquiries)
        if property_obj and not (self.instance and self.instance.pk):
            if property_obj.availability_status != 'available':
                raise ValidationError({
                    'property': f"Property '{property_obj.property_name}' is not available. Status: {property_obj.get_availability_status_display()}"
                })
        
        # 3. For editing, check property availability if changing property
        if property_obj and self.instance and self.instance.pk:
            if self.instance.property_field != property_obj:
                if property_obj.availability_status != 'available':
                    raise ValidationError({
                        'property': f"Cannot change to property '{property_obj.property_name}' as it is {property_obj.get_availability_status_display()}"
                    })
        
        # 4. Check for duplicate mobile number
        if mobile:
            duplicate_query = DirectEnquiry.objects.filter(customer_mobile=mobile)
            
            # Exclude current instance if editing
            if self.instance and self.instance.pk:
                duplicate_query = duplicate_query.exclude(pk=self.instance.pk)
            
            duplicate = duplicate_query.first()
            if duplicate:
                dup_info = f"Mobile number already registered with: {duplicate.customer_name}"
                if duplicate.company:
                    dup_info += f" ({duplicate.company.CompanyName})"
                
                '''
                raise ValidationError({
                    'customer_mobile': dup_info
                })
                '''
        
        # 5. Validate that property belongs to selected company
        if property_obj and not company:
            raise ValidationError({
                'property': "Please select a company before selecting a property"
            })
        
        # 6. Check if property is already reserved for another customer
        if property_obj and property_obj.availability_status == 'reserved':
            # Check if it's reserved for this customer (via AlphaData)
            try:
                alpha_data = AlphaData.objects.get(customer_mobile=mobile, IsActive=True)
                if property_obj.reserved_for != alpha_data:
                    raise ValidationError({
                        'property': f"Property is already reserved for {property_obj.reserved_for.customer_name}"
                    })
            except AlphaData.DoesNotExist:
                # No AlphaData for this mobile, so property should not be reserved
                if property_obj.reserved_for:
                    raise ValidationError({
                        'property': f"Property is already reserved for {property_obj.reserved_for.customer_name}"
                    })
        
        # 7. Validate preference → other preference dependency
        preference = cleaned_data.get('preference')
        other_pref = cleaned_data.get('other_preference')

        if preference == 'Other' and not other_pref:
            self.add_error(
                'other_preference',
                'Please specify other preference'
            )        
        return cleaned_data
    
    def save(self, commit=True):
        """Save the form with custom logic"""
        instance = super().save(commit=False)
        
        # Map form's 'property' field to model's 'property_field'
        property_obj = self.cleaned_data.get('property')
        instance.property_field = property_obj
        
        # Set created/modified by from request user if available
        if self.request and hasattr(self.request, 'user'):
            user = self.request.user
            if not instance.pk:  # New instance
                if hasattr(user, 'usermaster'):
                    instance.CreatedBy = user.usermaster
                    instance.InsertedBy = user.usermaster
            else:  # Existing instance
                if hasattr(user, 'usermaster'):
                    instance.ModifiedBy = user.usermaster
        
        if commit:
            # Save the instance
            instance.save()
            
            # Create/update AlphaData record
            self._handle_alpha_data(instance)
            
            # Handle property reservation
            self._handle_property_reservation(instance, property_obj)
            
            # Create assignment and status
            self._handle_assignment(instance)
        
        return instance
    
    def _handle_alpha_data(self, enquiry_instance):
        """Create or update AlphaData record"""
        # Try to find existing AlphaData by mobile
        alpha_data = AlphaData.objects.filter(
            customer_mobile=enquiry_instance.customer_mobile,
            customer_email=enquiry_instance.customer_email,
            DataSource=enquiry_instance.DataSource,
            IsActive=True
        ).first()

        
        if alpha_data:
            # Update existing record
            alpha_data.customer_name = enquiry_instance.customer_name
            alpha_data.customer_email = enquiry_instance.customer_email
            alpha_data.DataSource = enquiry_instance.DataSource
            alpha_data.company = enquiry_instance.company
            alpha_data.ModifiedBy = enquiry_instance.ModifiedBy or enquiry_instance.CreatedBy
            alpha_data.save()
        else:
            # Create new record
            alpha_data = AlphaData.objects.create(
                DataSource=enquiry_instance.DataSource,
                customer_name=enquiry_instance.customer_name,
                customer_email=enquiry_instance.customer_email,
                customer_mobile=enquiry_instance.customer_mobile,
                company=enquiry_instance.company,
                IsActive=True,
                CreatedBy=enquiry_instance.CreatedBy,
                ModifiedBy=enquiry_instance.CreatedBy,
                InsertedBy=enquiry_instance.InsertedBy
            )
        
        return alpha_data
    
    def _handle_property_reservation(self, enquiry_instance, property_obj):
        """Handle property reservation logic"""
        if not property_obj:
            return
        
        # Check if property needs to be reserved
        if property_obj.availability_status == 'available':
            # Get AlphaData for this customer
            alpha_data = AlphaData.objects.filter(
            customer_mobile=enquiry_instance.customer_mobile,
            customer_email=enquiry_instance.customer_email,
            DataSource=enquiry_instance.DataSource,
                IsActive=True
            ).first()
            
            if alpha_data:
                # Reserve the property
                property_obj.availability_status = 'reserved'
                property_obj.reserved_for = alpha_data
                property_obj.reserved_by = enquiry_instance.CreatedBy
                property_obj.reserved_until = timezone.now() + timezone.timedelta(days=7)
                property_obj.save()
                
                # Update AlphaData with property
                alpha_data.property = property_obj
                alpha_data.save()
    
    def _handle_assignment(self, enquiry_instance):
        """Create or update assignment record"""
        # Get AlphaData for this customer
        alpha_data = AlphaData.objects.filter(
            customer_mobile=enquiry_instance.customer_mobile,
            customer_email=enquiry_instance.customer_email,
            DataSource=enquiry_instance.DataSource,
            IsActive=True
        ).first()
        
        if not alpha_data:
            return
        
        # Create or get assignment
        assignment, created = Assignment.objects.get_or_create(
            alpha_data=alpha_data,
            defaults={
                'assign_to': enquiry_instance.CreatedBy,
                'assign_by': enquiry_instance.CreatedBy,
                'remark': f'Direct enquiry - {enquiry_instance.DataSource.DataSourceName}',
                'is_active': True
            }
        )
        
        # Get or create "New Lead" status
        status, _ = StatusMaster.objects.get_or_create(
            Status='New Lead',
            defaults={
                'IsActive': True,
                'CreatedBy': enquiry_instance.CreatedBy,
                'ModifiedBy': enquiry_instance.CreatedBy
            }
        )
        
        # Create or update attend record
        Attend.objects.update_or_create(
            Assignment=assignment,
            defaults={
                'AttendDateTime': timezone.now(),
                'Status': status,
                'StatusRemark': self._get_status_remark(enquiry_instance),
                'AttendBy': enquiry_instance.CreatedBy
            }
        )
    
    def _get_status_remark(self, enquiry_instance):
        """Generate status remark text"""
        parts = []
        
        if enquiry_instance.customer_name:
            parts.append(f"Customer: {enquiry_instance.customer_name}")
        
        if enquiry_instance.company:
            parts.append(f"Company: {enquiry_instance.company.CompanyName}")
        
        if enquiry_instance.property_field:
            parts.append(f"Property: {enquiry_instance.property_field.property_name} (Reserved)")
        else:
            parts.append("Property: Not selected")
        
        if enquiry_instance.DataSource:
            parts.append(f"Source: {enquiry_instance.DataSource.DataSourceName}")
        
        return " | ".join(parts)
    
    
    def property_details(self):
        """Get property details for template display"""
        property_obj = self.cleaned_data.get('property') if hasattr(self, 'cleaned_data') else None
        if not property_obj and self.instance and self.instance.property_field:
            property_obj = self.instance.property_field
        
        if property_obj:
            return {
                'id': property_obj.id,
                'name': property_obj.property_name,
                'code': property_obj.property_code,
                'type': property_obj.get_property_sub_type_display(),
                'price': property_obj.get_price_display(),
                'area': property_obj.get_area_display(),
                'bedrooms': property_obj.bedrooms,
                'bathrooms': property_obj.bathrooms,
                'status': property_obj.get_availability_status_display(),
                'is_available': property_obj.is_available(),
                'reserved_until': property_obj.reserved_until,
                'company_name': property_obj.company.CompanyName if property_obj.company else None
            }
        return None


class UserMasterForm(forms.ModelForm):
    Password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control form-control-sm',
                'type': 'password',
                'autocomplete': 'off'
            },
            render_value=True
        ),
        help_text='Leave blank to keep current password.'
    )

    class Meta:
        model = UserMaster
        fields = [
            'UserName', 'Email', 'Password', 'PrimaryContact', 'SecondaryContact',
            'Designation', 'UserRole', 'IsActive', 'Remark'
        ]
        widgets = {
            'UserName': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'Email': forms.EmailInput(attrs={'class': 'form-control form-control-sm'}),
            'PrimaryContact': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'SecondaryContact': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'Designation': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'UserRole': forms.Select(attrs={'class': 'form-select'}),
            'IsActive': forms.CheckboxInput(attrs={'class': 'form-check-input custom-dark-checkbox'}),
            'Remark': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
        }    
        
class AlphaDataEditForm(forms.ModelForm):  
    class Meta:
        model = AlphaData
        fields = [
            'DataSource', 'customer_name', 'customer_email', 'customer_mobile'
        ]
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control form-control-sm'})

# forms.py - Add to existing forms
from .models import Company, Property

# Company Forms
class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['CompanyName', 'CompanyWebsite', 'CompanySector','CompanyContactNo', 'IsActive']
        widgets = {
            'CompanyName': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'CompanyWebsite': forms.URLInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'https://example.com'}),
            'CompanySector': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'e.g., Real Estate, Technology'}),
            'CompanyContactNo': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '8095063190'}),
            'IsActive': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


# forms.py - Complete CustomerCompanyPropertyForm with duplicate prevention

from django import forms
from django.core.exceptions import ValidationError
from .models import DataSource, Company, Property, AlphaData

class CustomerCompanyPropertyForm(forms.Form):
    """Combined form for creating Customer, Company, and Property in one go
    with automatic assignment to current user and duplicate prevention"""
    
    # SECTION 1: Customer Information
    customer_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter customer full name',
            'required': True,
            'autocomplete': 'off'
        }),
        label="Customer Name *",
        help_text="Full name as per ID proof"
    )
    
    customer_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'customer@example.com',
            'autocomplete': 'off'
        }),
        label="Email Address",
        help_text="Optional, but must be unique if provided"
    )
    
    customer_mobile = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter 10-digit mobile number',
            'required': True,
            'autocomplete': 'off',
            'pattern': '[0-9]{10}',
            'title': 'Please enter a 10-digit mobile number'
        }),
        label="Mobile Number *",
        help_text="10-digit mobile number (must be unique)"
    )
    
    data_source = forms.ModelChoiceField(
        queryset=DataSource.objects.filter(IsActive=True).order_by('DataSourceName'),
        widget=forms.Select(attrs={
            'class': 'form-select',
            'required': True
        }),
        label="Data Source *",
        help_text="Where did this lead come from?"
    )
    
    # SECTION 2: Company Information
    COMPANY_CHOICES = [
        ('existing', 'Select Existing Company'),
        ('new', 'Create New Company')
    ]
    
    company_choice = forms.ChoiceField(
        choices=COMPANY_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input company-choice',
            'onchange': 'toggleCompanyFields()'
        }),
        label="Company Option",
        initial='existing',
        help_text="Choose whether to use existing company or create new"
    )
    
    existing_company = forms.ModelChoiceField(
        queryset=Company.objects.filter(IsActive=True).order_by('CompanyName'),
        widget=forms.Select(attrs={
            'class': 'form-select existing-company-select',
            'required': False
        }),
        label="Select Company",
        required=False,
        help_text="Choose from your existing companies"
    )
    
    # New Company Fields
    new_company_name = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control new-company-field',
            'placeholder': 'Enter company name',
            'required': False,
            'autocomplete': 'off'
        }),
        label="Company Name *",
        required=False,
        help_text="Unique company name"
    )
    
    new_company_website = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={
            'class': 'form-control new-company-field',
            'placeholder': 'https://example.com',
            'autocomplete': 'off'
        }),
        label="Company Website",
        help_text="Optional website URL"
    )
    
    new_company_sector = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control new-company-field',
            'placeholder': 'e.g., Real Estate, Technology, Manufacturing',
            'autocomplete': 'off'
        }),
        label="Company Sector",
        help_text="Industry or business sector"
    )
    
    # SECTION 3: Property Information
    create_property = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'onchange': 'togglePropertyFields()'
        }),
        label="Create Property for this Customer",
        initial=False,
        help_text="Check to create and auto-reserve a property for this customer"
    )
    
    # Property Fields
    property_name = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control property-field',
            'placeholder': 'Enter property name',
            'autocomplete': 'off'
        }),
        label="Property Name",
        help_text="Unique property name for this company"
    )
    
    property_category = forms.ChoiceField(
        choices=Property.PROPERTY_CATEGORY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select property-field'
        }),
        label="Property Category",
        required=False,
        initial='residential',
        help_text="Type of property"
    )
    
    property_sub_type = forms.ChoiceField(
        choices=Property.PROPERTY_SUB_TYPE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select property-field'
        }),
        label="Property Type",
        required=False,
        initial='flat',
        help_text="Specific property type"
    )
    
    transaction_type = forms.ChoiceField(
        choices=Property.TRANSACTION_TYPE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select property-field'
        }),
        label="Transaction Type",
        required=False,
        initial='sale',
        help_text="Sale, Rent, or Lease"
    )
    
    unit_type = forms.ChoiceField(
        choices=Property.UNIT_TYPE_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select property-field'
        }),
        label="Unit Type",
        required=False,
        initial='2BHK',
        help_text="Type of unit/apartment"
    )
    
    price = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control property-field',
            'placeholder': '0.00',
            'step': '0.01',
            'min': '0'
        }),
        label="Price (₹)",
        help_text="Total price in Indian Rupees"
    )
    
    super_builtup_area = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control property-field',
            'placeholder': '0.00',
            'step': '0.01',
            'min': '0'
        }),
        label="Super Built-up Area",
        help_text="Total area including walls and common areas"
    )
    
    area_unit = forms.ChoiceField(
        choices=[('sqft', 'Square Feet'), ('sqm', 'Square Meters')],
        widget=forms.Select(attrs={
            'class': 'form-select property-field'
        }),
        label="Area Unit",
        required=False,
        initial='sqft',
        help_text="Unit of measurement for area"
    )
    
    bedrooms = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control property-field',
            'placeholder': '2',
            'min': '0',
            'max': '10'
        }),
        label="Bedrooms",
        initial=2,
        help_text="Number of bedrooms"
    )
    
    bathrooms = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control property-field',
            'placeholder': '2',
            'min': '0',
            'max': '10'
        }),
        label="Bathrooms",
        initial=2,
        help_text="Number of bathrooms"
    )
    
    availability_status = forms.ChoiceField(
        choices=Property.AVAILABILITY_STATUS_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select property-field'
        }),
        label="Availability Status",
        required=False,
        initial='available',
        help_text="Current status of the property"
    )
    
    # SECTION 4: Remarks
    remarks = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Any additional remarks, special requirements, or notes...',
            'style': 'resize: none;'
        }),
        label="Remarks",
        help_text="Additional notes or special requirements"
    )
    
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)  # Get request if passed
        super().__init__(*args, **kwargs)
        
        # Set field attributes
        self.set_field_attributes()
        
        # If request is provided, we can do user-specific filtering
        if self.request and hasattr(self.request, 'user'):
            # Filter companies based on user if needed
            pass
    
    def set_field_attributes(self):
        """Set additional attributes for form fields"""
        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            if 'class' not in field.widget.attrs:
                if isinstance(field.widget, (forms.Select, forms.RadioSelect)):
                    if field_name == 'company_choice':
                        field.widget.attrs['class'] = 'form-check-input company-choice'
                    else:
                        field.widget.attrs['class'] = 'form-select'
                elif isinstance(field.widget, forms.CheckboxInput):
                    field.widget.attrs['class'] = 'form-check-input'
                elif isinstance(field.widget, forms.Textarea):
                    field.widget.attrs['class'] = 'form-control'
                else:
                    field.widget.attrs['class'] = 'form-control'
            
            # Add form-control-sm for smaller inputs
            if isinstance(field.widget, (forms.TextInput, forms.EmailInput, 
                                       forms.NumberInput, forms.URLInput)):
                field.widget.attrs['class'] += ' form-control-sm'
            
            # Add data-field attribute for JavaScript
            field.widget.attrs['data-field'] = field_name
    
    def clean_customer_mobile(self):
        """Validate customer mobile number"""
        mobile = self.cleaned_data.get('customer_mobile', '').strip()
        
        # Check if mobile is provided
        if not mobile:
            raise ValidationError("Mobile number is required")
        
        # Check if it's a valid Indian mobile number (10 digits)
        if len(mobile) != 10 or not mobile.isdigit():
            raise ValidationError("Please enter a valid 10-digit mobile number")
        
        # Check for duplicate (if form is being submitted)
        if self.is_bound and mobile:
            # Exclude current instance if updating
            query = AlphaData.objects.filter(
                customer_mobile=mobile,
                IsActive=True
            )
            
            # If we're checking a new record (no instance yet), query as is
            if query.exists():
                raise ValidationError(f"A customer with mobile number '{mobile}' already exists.")
        
        return mobile
    
    def clean_customer_email(self):
        """Validate customer email"""
        email = self.cleaned_data.get('customer_email', '').strip().lower()
        
        # If email is provided, validate it
        if email:
            # Basic email format validation
            if '@' not in email or '.' not in email.split('@')[-1]:
                raise ValidationError("Please enter a valid email address")
            
            # Check for duplicate (if form is being submitted)
            if self.is_bound:
                query = AlphaData.objects.filter(
                    customer_email__iexact=email,
                    IsActive=True
                )
                
                if query.exists():
                    raise ValidationError(f"A customer with email '{email}' already exists.")
        
        return email if email else None
    
    def clean_new_company_name(self):
        """Validate new company name"""
        company_choice = self.cleaned_data.get('company_choice')
        company_name = self.cleaned_data.get('new_company_name', '').strip()
        
        # Only validate if creating new company
        if company_choice == 'new':
            if not company_name:
                raise ValidationError("Company name is required when creating new company")
            
            # Check for duplicate company name
            if self.is_bound:
                query = Company.objects.filter(
                    CompanyName__iexact=company_name,
                    IsActive=True
                )
                
                if query.exists():
                    raise ValidationError(f"A company with name '{company_name}' already exists.")
            
            # Check minimum length
            if len(company_name) < 2:
                raise ValidationError("Company name must be at least 2 characters long")
        
        return company_name
    
    def clean_property_name(self):
        """Validate property name"""
        create_property = self.cleaned_data.get('create_property')
        property_name = self.cleaned_data.get('property_name', '').strip()
        company_choice = self.cleaned_data.get('company_choice')
        existing_company = self.cleaned_data.get('existing_company')
        new_company_name = self.cleaned_data.get('new_company_name', '').strip()
        
        # Only validate if creating property
        if create_property:
            if not property_name:
                raise ValidationError("Property name is required when creating property")
            
            # Get the company object for duplicate check
            company = None
            if company_choice == 'existing':
                company = existing_company
            else:
                # Try to get company by name for duplicate check
                if new_company_name:
                    company = Company.objects.filter(
                        CompanyName__iexact=new_company_name,
                        IsActive=True
                    ).first()
            
            # Check for duplicate property name within the same company
            if company and self.is_bound:
                query = Property.objects.filter(
                    company=company,
                    property_name__iexact=property_name,
                    IsActive=True
                )
                
                if query.exists():
                    raise ValidationError(
                        f"A property with name '{property_name}' already exists for {company.CompanyName}."
                    )
            
            # Check minimum length
            if len(property_name) < 2:
                raise ValidationError("Property name must be at least 2 characters long")
        
        return property_name
    
    def clean_price(self):
        """Validate property price"""
        create_property = self.cleaned_data.get('create_property')
        price = self.cleaned_data.get('price')
        
        if create_property and price is not None:
            if price <= 0:
                raise ValidationError("Price must be greater than 0")
            if price > 1000000000000:  # 1 trillion
                raise ValidationError("Price is too high")
        
        return price
    
    def clean_super_builtup_area(self):
        """Validate property area"""
        create_property = self.cleaned_data.get('create_property')
        area = self.cleaned_data.get('super_builtup_area')
        
        if create_property and area is not None:
            if area <= 0:
                raise ValidationError("Area must be greater than 0")
            if area > 100000:  # 100,000 sq ft
                raise ValidationError("Area is too large")
        
        return area
    
    def clean_bedrooms(self):
        """Validate number of bedrooms"""
        create_property = self.cleaned_data.get('create_property')
        bedrooms = self.cleaned_data.get('bedrooms')
        
        if create_property and bedrooms is not None:
            if bedrooms < 0:
                raise ValidationError("Number of bedrooms cannot be negative")
            if bedrooms > 20:
                raise ValidationError("Number of bedrooms is too high")
        
        return bedrooms or 2  # Default to 2
    
    def clean_bathrooms(self):
        """Validate number of bathrooms"""
        create_property = self.cleaned_data.get('create_property')
        bathrooms = self.cleaned_data.get('bathrooms')
        
        if create_property and bathrooms is not None:
            if bathrooms < 0:
                raise ValidationError("Number of bathrooms cannot be negative")
            if bathrooms > 20:
                raise ValidationError("Number of bathrooms is too high")
        
        return bathrooms or 2  # Default to 2
    
    def clean(self):
        """Form-wide validation"""
        cleaned_data = super().clean()
        
        # Get cleaned values
        company_choice = cleaned_data.get('company_choice')
        create_property = cleaned_data.get('create_property')
        existing_company = cleaned_data.get('existing_company')
        new_company_name = cleaned_data.get('new_company_name')
        property_name = cleaned_data.get('property_name')
        price = cleaned_data.get('price')
        
        # VALIDATION 1: Company selection validation
        if company_choice == 'existing':
            if not existing_company:
                self.add_error('existing_company', 'Please select a company')
        else:
            if not new_company_name:
                self.add_error('new_company_name', 'Company name is required')
        
        # VALIDATION 2: Property creation validation
        if create_property:
            if not property_name:
                self.add_error('property_name', 'Property name is required')
            if price is None:
                self.add_error('price', 'Price is required for property')
        
        # VALIDATION 3: Ensure either customer email or mobile is provided
        customer_email = cleaned_data.get('customer_email')
        customer_mobile = cleaned_data.get('customer_mobile')
        
        if not customer_email and not customer_mobile:
            self.add_error('customer_email', 'Either email or mobile number is required')
            self.add_error('customer_mobile', 'Either email or mobile number is required')
        
        # VALIDATION 4: Auto-calculate price per sqft if possible
        if create_property and price and cleaned_data.get('super_builtup_area'):
            try:
                price_per_sqft = price / cleaned_data['super_builtup_area']
                # You can add this to cleaned_data if needed
                cleaned_data['_calculated_price_per_sqft'] = price_per_sqft
            except ZeroDivisionError:
                pass
        
        # VALIDATION 5: Ensure property name is not too similar to existing ones
        if create_property and property_name and company_choice == 'existing' and existing_company:
            similar_properties = Property.objects.filter(
                company=existing_company,
                property_name__icontains=property_name[:10],  # Check first 10 chars
                IsActive=True
            ).exclude(property_name__iexact=property_name)
            
            if similar_properties.exists():
                self.add_error('property_name', 
                    f'Similar property names exist: {", ".join([p.property_name for p in similar_properties[:3]])}')
        
        return cleaned_data
    
    def get_initial_for_field(self, field, field_name):
        """Get initial value for field, can be overridden for dynamic defaults"""
        if field_name == 'company_choice' and not self.initial.get('company_choice'):
            return 'existing'
        return super().get_initial_for_field(field, field_name)


# Optional: Form for updating existing records
class CustomerUpdateForm(forms.ModelForm):
    """Form for updating existing customer information"""
    
    class Meta:
        model = AlphaData
        fields = [
            'customer_name', 
            'customer_email', 
            'customer_mobile',
            'customer_budget',
            'customer_preference',
            'preference_other',
            'customer_remarks',
            'company',
            'property',
            'DataSource'
        ]
        widgets = {
            'customer_name': forms.TextInput(attrs={'class': 'form-control'}),
            'customer_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'customer_mobile': forms.TextInput(attrs={'class': 'form-control'}),
            'company': forms.Select(attrs={'class': 'form-select'}),
            'property': forms.Select(attrs={'class': 'form-select'}),
            'DataSource': forms.Select(attrs={'class': 'form-select'}),
            'customer_budget': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter budget'
            }),
            'customer_preference': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter preference'
            }),
            'preference_other': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Other preference'
            }),
            'customer_remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Remarks'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Make customer_mobile read-only for existing records
        if self.instance and self.instance.pk:
            self.fields['customer_mobile'].widget.attrs['readonly'] = True
            self.fields['customer_mobile'].widget.attrs['class'] = 'form-control bg-light'
    
    def clean_customer_mobile(self):
        """Prevent mobile number change for existing records"""
        if self.instance and self.instance.pk:
            return self.instance.customer_mobile
        return self.cleaned_data['customer_mobile']


# Optional: Quick customer form for simple entries
class QuickCustomerForm(forms.ModelForm):
    """Simplified form for quick customer entry"""
    
    class Meta:
        model = AlphaData
        fields = ['customer_name', 'customer_mobile', 'DataSource']
        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Customer Name',
                'required': True
            }),
            'customer_mobile': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Mobile Number',
                'required': True
            }),
            'DataSource': forms.Select(attrs={'class': 'form-select'}),
        }
    
    def clean_customer_mobile(self):
        mobile = self.cleaned_data.get('customer_mobile', '').strip()
        
        if not mobile:
            raise ValidationError("Mobile number is required")
        
        if len(mobile) != 10 or not mobile.isdigit():
            raise ValidationError("Please enter a valid 10-digit mobile number")
        
        if AlphaData.objects.filter(customer_mobile=mobile, IsActive=True).exists():
            raise ValidationError("A customer with this mobile number already exists")
        
        return mobile
    
    
class MultipleFileInput(forms.FileInput):
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={
            'class': 'form-control form-control-sm',
            'multiple': True,
            'accept': 'image/*'
        }))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data if d]
        else:
            result = single_file_clean(data, initial)
        return result

# forms.py - Update PropertyForm to remove property_unit references
class PropertyForm(forms.ModelForm):

    brochure_file = forms.FileField(required=False, label="Upload Brochure (PDF)")
    property_images = MultipleFileField(
        required=False,
        label="Upload Property Images"
    )
    new_project_type = forms.CharField(
        max_length=20,
        required=False,
        label="Or Add New Project Type",
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-sm',
            'placeholder': 'e.g. G7'
        })
    )
    class Meta:
        model = Property
        fields = [

            # =====================
            # BASIC
            # =====================
            'company',
            'property_name',
            'property_category',
            'property_sub_type',
            'transaction_type',
            'project_type',
            'sales_status',

            # =====================
            # UNIT DETAILS
            # =====================
            'unit_type',
            'floor_number',
            'bedrooms',
            'bathrooms',
            'balconies',
            'car_parking',
            'furnishing_status',
            'availability_status',

            # =====================
            # PRICING
            # =====================
            'price',
            'price_per_sqft',
            'maintenance_charges',
            'security_deposit',
            'price_negotiable',

            # =====================
            # AREA
            # =====================
            'super_builtup_area',
            'builtup_area',
            'carpet_area',
            'area_unit',

            # =====================
            # LOCATION (NEW)
            # =====================
            'city',
            'locality',
            'landmark',
            'pincode',
            'latitude',
            'longitude',

            # =====================
            # OWNERSHIP / LEGAL (NEW)
            # =====================
            'ownership_type',
            'rera_number',
            'possession_status',
            'possession_date',

            # =====================
            # DESCRIPTION (NEW)
            # =====================
            'short_description',
            'detailed_description',
            # =====================
            # Amenity (NEW)
            # =====================
             'amenities',
             
            # =====================
            # FLAGS
            # =====================
            'crm_visibility',
            'website_slug',
            'custom_domain',
            'IsActive',
            # =====================
            # Property Contact Details
            # =====================            
            'contact_name',
            'contact_email',
            'contact_phone',
            'contact_whatsapp',
            'brochure_drive_url',
        ]
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select form-select-sm', 'required': 'required'}),
            'property_name': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter property name', 'required': 'required'}),
            'property_category': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'property_sub_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'transaction_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'project_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'sales_status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            # Unit widgets
            'unit_type': forms.Select(attrs={'class': 'form-select form-select-sm', 'required': 'required'}),
            'floor_number': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter floor number'}),
            'bedrooms': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter number of bedrooms'}),
            'bathrooms': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter number of bathrooms'}),
            'balconies': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter number of balconies'}),
            'car_parking': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter car parking count'}),
            'furnishing_status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'availability_status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            # Pricing widgets
            'price': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '0.00', 'step': '0.01'}),
            'price_per_sqft': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '0.00', 'step': '0.01'}),
            'maintenance_charges': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '0.00', 'step': '0.01'}),
            'security_deposit': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '0.00', 'step': '0.01'}),
            'price_negotiable': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            # Area widgets
            'super_builtup_area': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '0.00', 'step': '0.01'}),
            'builtup_area': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '0.00', 'step': '0.01'}),
            'carpet_area': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'placeholder': '0.00', 'step': '0.01'}),
            'area_unit': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            # Other widgets
            'crm_visibility': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'website_slug': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter website slug'}),
            'custom_domain': forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Enter custom domain'}),
            'IsActive': forms.CheckboxInput(attrs={'class': 'form-check-input', 'checked': 'checked'}),
            # Location
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'locality': forms.TextInput(attrs={'class': 'form-control'}),
            'landmark': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'latitude': forms.TextInput(attrs={'class': 'form-control'}),
            'longitude': forms.TextInput(attrs={'class': 'form-control'}),

            # Ownership
            'ownership_type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'rera_number': forms.TextInput(attrs={'class': 'form-control'}),
            'possession_date': forms.DateInput(
                attrs={'type': 'date', 'class': 'form-control'}
            ),
            'possession_status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            

            # Description
            'short_description': forms.Textarea(
                attrs={'rows': 2, 'class': 'form-control'}
            ),
            'detailed_description': forms.Textarea(
                attrs={'rows': 4, 'class': 'form-control'}
            ),
            'amenities': forms.CheckboxSelectMultiple(),
            'brochure_drive_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Leave blank if uploading a file below'
            }),
            
        }
        labels = {
            'property_name': 'Property Name',
            'company': 'Company',
            'IsActive': 'Active',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['company'].queryset = Company.objects.filter(IsActive=True)

        # Build project_type choices from the model's static choices
        # PLUS any distinct free-text values already saved in the DB
        existing_values = (
            Property.objects
            .exclude(project_type__isnull=True)
            .exclude(project_type='')
            .values_list('project_type', flat=True)
            .distinct()
        )
        static_codes = dict(Property.PROJECT_TYPE_CHOICES)
        dynamic_choices = [(v, static_codes.get(v, v)) for v in existing_values]

        # Merge static + dynamic, de-duplicated, keep static ones first
        combined = list(Property.PROJECT_TYPE_CHOICES)
        seen_codes = {c for c, _ in combined}
        for code, label in dynamic_choices:
            if code not in seen_codes:
                combined.append((code, label))
                seen_codes.add(code)

        self.fields['project_type'] = forms.ChoiceField(
            choices=[('', '---------')] + combined,
            required=False,
            widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
        )

        self.fields['company'].required = True
        self.fields['property_name'].required = True
        self.fields['unit_type'].required = True

        self.fields['IsActive'].initial = True
        self.fields['availability_status'].initial = 'available'

    def clean(self):
        cleaned_data = super().clean()
        price = cleaned_data.get('price')
        price_per_sqft = cleaned_data.get('price_per_sqft')
        super_builtup_area = cleaned_data.get('super_builtup_area')

        if price and super_builtup_area and not price_per_sqft:
            try:
                cleaned_data['price_per_sqft'] = price / super_builtup_area
            except Exception:
                pass

        project_type = cleaned_data.get('project_type')
        new_project_type = cleaned_data.get('new_project_type', '').strip()

        if project_type and new_project_type:
            self.add_error('new_project_type', "Choose an existing project type OR enter a new one, not both.")

        return cleaned_data

# forms.py

class PropertyMediaForm(forms.ModelForm):
    uploaded_file = forms.FileField(required=False, label="Upload File")

    class Meta:
        model = PropertyMedia
        fields = ['media_type', 'title', 'google_drive_url', 'is_cover']
        widgets = {
            'media_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'google_drive_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Leave blank if uploading a file below'
            }),
        }


class RoleMasterForm(forms.ModelForm):
    class Meta:
        model = RoleMaster
        fields = [
            'RoleTitle', 'RoleDescription', 'Remark', 'IsActive',
            'CanAccessCore', 'CanAccessMaster', 'CanAccessRoleModule',
            'CanAccessUserModule', 'CanAccessAssignment', 'CanAccessMonitor',
            'CanAccessSalesExecutive'
        ]
        widgets = {
            'RoleTitle': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'RoleDescription': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'Remark': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'IsActive': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'CanAccessCore': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'CanAccessMaster': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'CanAccessRoleModule': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'CanAccessUserModule': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'CanAccessAssignment': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'CanAccessMonitor': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'CanAccessSalesExecutive': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        
        labels = {
            'CanAccessSalesExecutive': 'Access to Sales Executive Module',
        }
from django import forms
from .models import Attend, StatusMaster, SubStatusMaster, Company, Property,  AlphaData
from django.utils import timezone

# forms.py मध्ये AttendForm update करा
from django import forms
from django.utils import timezone
from datetime import timedelta

# forms.py मध्ये AttendForm temporary fix करा
class AttendForm(forms.ModelForm):
    class Meta:
        model = Attend
        fields = [
            'Status', 'ConfirmSubStatus', 'ConfirmValue', 
            'StatusRemark','ReminderDate'
            # Temporary remove follow-up fields: 
            # 'needs_follow_up', 'follow_up_date', 'follow_up_notes'
        ]
        widgets = {
            'ReminderDate': forms.DateInput(attrs={'type': 'date'}),
            'Status': forms.Select(attrs={
                'class': 'form-select form-select-sm',
                'id': 'id_Status',
                'required': 'required'
            }),
            'ConfirmSubStatus': forms.Select(attrs={
                'class': 'form-select form-select-sm',
                'id': 'id_ConfirmSubStatus'
            }),
            'ConfirmValue': forms.NumberInput(attrs={
                'class': 'form-control form-control-sm',
                'id': 'id_ConfirmValue',
                'step': '0.01',
                'placeholder': '0.00'
            }),
            'StatusRemark': forms.Textarea(attrs={
                'class': 'form-control form-control-sm',
                'id': 'id_StatusRemark',
                'rows': 3,
                'placeholder': 'Enter remarks...'
            }),
            # Temporary remove follow-up widgets
        }
        labels = {
            'Status': 'Status *',
            'ConfirmSubStatus': 'Confirm Sub Status',
            'ConfirmValue': 'Confirm Value (₹)',
            'StatusRemark': 'Remarks',
            # Temporary remove follow-up labels
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Make Status field required
        self.fields['Status'].required = True
        
        # Filter active statuses
        self.fields['Status'].queryset = StatusMaster.objects.filter(IsActive=True)
        
        # Filter active sub-statuses
        self.fields['ConfirmSubStatus'].queryset = SubStatusMaster.objects.filter(IsActive=True)

class PropertyAssignmentForm(forms.Form):
    company = forms.ModelChoiceField(
        queryset=Company.objects.filter(IsActive=True),
        widget=forms.Select(attrs={
            'class': 'form-select', 
            'id': 'id_company',
            'onchange': 'loadProperties(this.value)'
        }),
        label="Select Company *",
        required=True
    )
    
    property = forms.ModelChoiceField(
        queryset=Property.objects.none(),
        widget=forms.Select(attrs={
            'class': 'form-select', 
            'id': 'id_property',
            'onchange': 'loadUnits(this.value)',
            'disabled': True
        }),
        label="Select Property *",
        required=True
    )
    
    
    
    def __init__(self, *args, **kwargs):
        self.customer = kwargs.pop('customer', None)
        super().__init__(*args, **kwargs)
        
        if self.customer and self.customer.company:
            # Set initial company
            self.fields['company'].initial = self.customer.company
            
            # Load properties for this company
            self.fields['property'].queryset = Property.objects.filter(
                company=self.customer.company,
                IsActive=True
            )
            self.fields['property'].widget.attrs['disabled'] = False
            
            if self.customer.property:
                # Set initial property
                self.fields['property'].initial = self.customer.property
                
                # Load units for this property
                self.fields['property_unit'].queryset = PropertyUnit.objects.filter(
                    property=self.customer.property,
                    IsActive=True
                ).filter(
                    Q(availability_status='available') |
                    Q(availability_status='reserved', reserved_for=self.customer)
                )
                self.fields['property_unit'].widget.attrs['disabled'] = False

class CustomerUpdateForm(forms.ModelForm):
    class Meta:
        model = AlphaData
        fields = [
            'customer_name',
            'customer_email',
            'customer_mobile',
            'customer_budget',
            'customer_preference',
            'preference_other',
            'customer_remarks',
        ]

        widgets = {
            'customer_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter full name'
            }),
            'customer_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address'
            }),
            'customer_mobile': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter mobile number'
            }),
            'customer_budget': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter budget (₹)'
            }),
            'customer_preference': forms.Select(attrs={
                'class': 'form-control'
            }),
            'preference_other': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Specify preference if Other'
            }),
            'customer_remarks': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional remarks'
            }),
        }

        labels = {
            'customer_name': 'Full Name *',
            'customer_email': 'Email Address',
            'customer_mobile': 'Mobile Number *',
            'customer_budget': 'Customer Budget',
            'customer_preference': 'Preference',
            'preference_other': 'Other Preference',
            'customer_remarks': 'Remarks',
        }

class ExtendReservationForm(forms.Form):
    extend_days = forms.ChoiceField(
        choices=[(7, '7 Days'), (14, '14 Days'), (30, '30 Days')],
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Extend For",
        initial=7
    )
    
class AssignmentHistoryForm(forms.ModelForm):
    class Meta:
        model = AssignmentHistory
        fields = ['Assignment', 'History']
        widgets = {
            'Assignment': forms.Select(attrs={'class': 'form-control form-control-sm'}),
            'History': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 3, 'readonly': 'readonly'}),
        }

class AssignmentForm(forms.ModelForm):
    class Meta:
        model = Assignment
        fields = ['alpha_data', 'assign_to', 'remark', 'is_active']
        widgets = {
            'alpha_data': forms.Select(attrs={'class': 'form-control form-control-sm'}),
            'assign_to': forms.Select(attrs={'class': 'form-control form-control-sm'}),
            'remark': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class ImportTrackForm(forms.ModelForm):
    class Meta:
        model = ImportTrack
        fields = ['DataSource', 'Campaign', 'Topic', 'ImportFileName', 'Remark', 'IsActive']
        widgets = {
            'Remark': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs['class'] = 'form-control form-control-sm'
            else:
                field.widget.attrs['class'] = 'form-control form-control-sm'
        self.fields['Topic'].queryset = Topic.objects.filter(IsActive=True)
        self.fields['Campaign'].queryset = Campaign.objects.filter(IsActive=True)
        self.fields['DataSource'].queryset = DataSource.objects.filter(IsActive=True)

class TopicForm(ModelForm):
    class Meta:
        model = Topic
        fields = [
            "TopicTitle",
            "IsActive",
        ]
        widgets = {
            "TopicTitle": forms.TextInput(
                attrs={"class": "form-control form-control-sm"}
            ),
            "IsActive": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

class DataSourceForm(ModelForm):
    class Meta:
        model = DataSource
        fields = [
            "DataSourceName",
            "Remark",
            "IsActive",
        ]
        widgets = {
            "DataSourceName": forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            "Remark": forms.TextInput(
                attrs={"class": "form-control form-control-sm"}
            ),
            "IsActive": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

class CampaignForm(forms.ModelForm):
    class Meta:
        model = Campaign
        fields = ['Topic', 'CampaignTitle', 'FromDate', 'ToDate', 'Remark', 'IsActive']
        widgets = {
            'Topic': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'CampaignTitle': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'FromDate': forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'}),
            'ToDate': forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'}),
            'Remark': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
            'IsActive': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


from django.utils.text import slugify

class SaasTenantOnboardingForm(forms.Form):
    company_name = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': 'form-control form-control-sm'}))
    website = forms.URLField(required=False, widget=forms.URLInput(attrs={'class': 'form-control form-control-sm'}))
    sector = forms.CharField(max_length=255, required=False, widget=forms.TextInput(attrs={'class': 'form-control form-control-sm'}))
    contact_no = forms.CharField(max_length=15, required=False, widget=forms.TextInput(attrs={'class': 'form-control form-control-sm'}))
    company_email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control form-control-sm'}))
    address = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}))
    subdomain = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-control form-control-sm', 'placeholder': 'Auto-slugified if blank'}))
    logo = forms.ImageField(required=False, widget=forms.ClearableFileInput(attrs={'class': 'form-control form-control-sm'}))

    admin_name = forms.CharField(max_length=128, widget=forms.TextInput(attrs={'class': 'form-control form-control-sm'}))
    admin_email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control form-control-sm'}))
    admin_mobile = forms.CharField(max_length=15, required=False, widget=forms.TextInput(attrs={'class': 'form-control form-control-sm'}))
    admin_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control form-control-sm'}))

    def clean_company_name(self):
        name = self.cleaned_data['company_name']
        if Company.objects.filter(CompanyName__iexact=name).exists():
            raise forms.ValidationError("A company with this name already exists.")
        return name

    def clean_subdomain(self):
        sub = self.cleaned_data.get('subdomain')
        if sub:
            slug = slugify(sub)
            if Company.objects.filter(subdomain__iexact=slug).exists():
                raise forms.ValidationError("This subdomain is already taken.")
            return slug
        return sub

    def clean_admin_email(self):
        email = self.cleaned_data['admin_email']
        if UserMaster.objects.filter(Email__iexact=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email


