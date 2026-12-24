from django import forms
from .models import UtilityFileUpload
from django import forms
from .models import UtilityFileUpload
from django import forms
from core.models import AlphaData, DataSource, Topic, Campaign, LeadProposal, ImportTrack, PersonProfile, CompanyProfile
from django.forms import TextInput, EmailInput, URLInput, NumberInput, Select, CheckboxInput
from django import forms
from core.models import AlphaData
from django.core.exceptions import ValidationError

class AlphaDataForm(forms.ModelForm):
    class Meta:
        model = AlphaData
        fields = '__all__'
        widgets = {
            # Hidden fields
            'Topic': forms.HiddenInput(),
            'DataSource': forms.HiddenInput(),
            'Campaign': forms.HiddenInput(),
            'LeadValue': forms.HiddenInput(),
            'SponsorSectorName': forms.HiddenInput(),
            'AwardSectorName': forms.HiddenInput(),
            'LeadProposal': forms.HiddenInput(),
            'DataGenerationTs': forms.HiddenInput(),
            'ImportTrack': forms.HiddenInput(),
            'CreatedBy': forms.HiddenInput(),
            'ModifiedBy': forms.HiddenInput(),
            'CreatedTs': forms.HiddenInput(),
            'ModifiedTs': forms.HiddenInput(),
            'InsertedBy': forms.HiddenInput(),
            'SourcePerson': forms.HiddenInput(),
            'SourceCompany': forms.HiddenInput(),
            'IsActive': forms.HiddenInput(),
            
            # Special widget types
            'CompanyWebsite': forms.URLInput(attrs={'class': 'form-control'}),
            'LinkedinUrl': forms.URLInput(attrs={'class': 'form-control'}),
            'Sectors': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Apply Bootstrap classes consistently
        for field_name, field in self.fields.items():
            if not isinstance(field.widget, forms.HiddenInput):
                if isinstance(field.widget, forms.Select):
                    field.widget.attrs['class'] = 'form-select'
                elif not isinstance(field.widget, (forms.URLInput, forms.Textarea)):
                    field.widget.attrs['class'] = 'form-control'
            
            # Set non-required fields
            if field_name in ['LinkedinUrl', 'PersonEmailId2', 'PersonContactNumber2', 'PersonContactNumber3']:
                field.required = False

                
class RawDataFilterForm(forms.Form):
    company_name = forms.CharField(required=False, widget=forms.TextInput(attrs={'placeholder': 'Company Name'}))
    person_name = forms.CharField(required=False, widget=forms.TextInput(attrs={'placeholder': 'Person Name'}))
    email = forms.CharField(required=False, widget=forms.TextInput(attrs={'placeholder': 'Email'}))
    processed = forms.BooleanField(required=False, label='Show processed only')
    
class UtilityFileUploadForm(forms.ModelForm):
    class Meta:
        model = UtilityFileUpload
        fields = ['FileName', 'RawDataSource', 'RowDataSourceDetails']  # ⛔ Removed DataSourceFrom
        widgets = {
            'FileName': forms.FileInput(attrs={'class': 'form-control'}),
            'RawDataSource': forms.Select(attrs={'class': 'form-select'}),
            'RowDataSourceDetails': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if not isinstance(self.fields[field].widget, (forms.FileInput, forms.Select)):
                self.fields[field].widget.attrs['class'] = 'form-control'

    # def clean_FileName(self):
    #     file = self.cleaned_data.get('FileName')
    #     if file and UtilityFileUpload.objects.filter(FileName__icontains=file.name).exists():
    #         raise forms.ValidationError("🚫 This file has already been uploaded.")
    #     return file
