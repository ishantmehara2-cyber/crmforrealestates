from django import forms
from .models import RentalRenewal

class RentalRenewalForm(forms.ModelForm):

    class Meta:
        model = RentalRenewal
        fields = "__all__"

        widgets = {
            "start_date": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),

            "total_months": forms.NumberInput(attrs={
                "class": "form-control"
            }),

            "tenant_name": forms.TextInput(attrs={
                "class": "form-control"
            }),

            "tenant_mobile": forms.TextInput(attrs={
                "class": "form-control"
            }),

            "owner_name": forms.TextInput(attrs={
                "class": "form-control"
            }),

            "owner_mobile": forms.TextInput(attrs={
                "class": "form-control"
            }),

            "manual_property_name": forms.TextInput(attrs={
                "class": "form-control"
            }),

            "agent_mobile": forms.TextInput(attrs={
                "class": "form-control"
            }),

            "remarks": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3
            }),

            "property": forms.Select(attrs={
                "class": "form-select"
            }),

            "agent": forms.Select(attrs={
                "class": "form-select"
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Automatically style any field not defined above
        for name, field in self.fields.items():
            if not field.widget.attrs.get("class"):
                field.widget.attrs["class"] = "form-control"