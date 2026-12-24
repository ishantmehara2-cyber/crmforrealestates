from django.contrib import admin
from django.db import models
from django.utils.html import format_html
from .models import (
    RoleMaster,
    UserMaster,
    Topic,
    DataSource,
    Campaign,
    ImportTrack,
    SectorMaster,
    LeadProposal,
    Amenity,
    Company,
    Property,
    PropertyMedia,
    AlphaData,
    Customer,
    DirectEnquiry,
    Assignment,
    AssignmentHistory,
    StatusMaster,
    SubStatusMaster,
    Attend,
    AttendHistory,
)


class TenantAdminMixin:
    """
    Admin Mixin that scopes querysets to request.tenant / user.company
    and automatically assigns company on object save.
    """
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        tenant = getattr(request, 'tenant', None)
        if tenant:
            if hasattr(self.model, 'company'):
                return qs.filter(models.Q(company=tenant) | models.Q(company__isnull=True))
            elif hasattr(self.model, 'agent'):
                return qs.filter(models.Q(agent=tenant) | models.Q(agent__isnull=True))
        return qs

    def save_model(self, request, obj, form, change):
        if not change and hasattr(obj, 'company') and not getattr(obj, 'company', None):
            tenant = getattr(request, 'tenant', None)
            if tenant:
                obj.company = tenant
        super().save_model(request, obj, form, change)



# ---------------------------------------------------------------------------
# Master / lookup tables
# ---------------------------------------------------------------------------

@admin.register(RoleMaster)
class RoleMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "RoleTitle", "RoleDescription", "IsActive", "CreatedTs", "ModifiedTs")
    list_filter = ("IsActive",)
    search_fields = ("RoleTitle", "RoleDescription")


@admin.register(UserMaster)
class UserMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "UserName", "Email", "company", "UserRole", "Designation", "IsActive", "CreatedTs")
    list_filter = ("IsActive", "company", "UserRole")
    search_fields = ("UserName", "Email", "Designation")
    autocomplete_fields = ("UserRole", "company")


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("TopicId", "TopicTitle", "IsActive", "CreatedTs", "ModifiedTs")
    list_filter = ("IsActive",)
    search_fields = ("TopicTitle",)


@admin.register(DataSource)
class DataSourceAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = ("Id", "DataSourceName", "company", "IsActive", "CreatedBy", "CreatedTs")
    list_filter = ("IsActive", "company")
    search_fields = ("DataSourceName",)
    autocomplete_fields = ("company", "CreatedBy", "ModifiedBy")


@admin.register(Campaign)
class CampaignAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = ("Id", "CampaignTitle", "company", "Topic", "FromDate", "ToDate", "IsActive")
    list_filter = ("IsActive", "company", "Topic")
    search_fields = ("CampaignTitle",)
    autocomplete_fields = ("company", "Topic", "CreatedBy", "ModifiedBy")


@admin.register(ImportTrack)
class ImportTrackAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = ("id", "ImportFileName", "company", "DataSource", "Campaign", "Topic", "IsActive", "CreatedTs")
    list_filter = ("IsActive", "company", "DataSource", "Topic")
    search_fields = ("ImportFileName",)
    autocomplete_fields = ("company", "DataSource", "Campaign", "Topic", "CreatedBy", "ModifiedBy")


@admin.register(SectorMaster)
class SectorMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "Sector", "IsActive", "CreatedTs")
    list_filter = ("IsActive",)
    search_fields = ("Sector",)


@admin.register(LeadProposal)
class LeadProposalAdmin(admin.ModelAdmin):
    list_display = ("id", "LeadProposalTitle")
    search_fields = ("LeadProposalTitle",)


@admin.register(Amenity)
class AmenityAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "icon", "IsActive")
    list_filter = ("IsActive",)
    search_fields = ("name",)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("id", "CompanyName", "subdomain", "workspace_url", "CompanySector", "CompanyContactNo", "IsActive", "CreatedTs")
    list_filter = ("IsActive", "CompanySector")
    search_fields = ("CompanyName", "subdomain", "custom_domain", "CompanySector", "CompanyContactNo")
    autocomplete_fields = ("CreatedBy", "ModifiedBy")

    def workspace_url(self, obj):
        if obj.subdomain:
            url = f"http://{obj.subdomain}.localhost:8000/crm/login/"
            return format_html('<a href="{}" target="_blank" style="font-weight:bold; color:#0d6efd;">{}</a>', url, f"{obj.subdomain}.localhost:8000/crm/")
        return "-"
    workspace_url.short_description = "Workspace Login Link"


# ---------------------------------------------------------------------------
# Property + media
# ---------------------------------------------------------------------------

class PropertyMediaInline(admin.TabularInline):
    model = PropertyMedia
    extra = 1
    fields = ("media_type", "title", "google_drive_url", "is_cover", "IsActive")


@admin.register(Property)
class PropertyAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = (
        "id", "property_code", "property_name", "company", "property_category",
        "unit_type", "transaction_type", "availability_status",
        "price", "city", "locality", "IsActive",
    )
    list_filter = (
        "company", "property_category", "property_sub_type", "transaction_type",
        "availability_status", "sales_status", "IsActive", "city",
    )
    search_fields = ("property_code", "property_name", "city", "locality", "pincode")
    autocomplete_fields = ("company", "reserved_for", "reserved_by", "CreatedBy", "ModifiedBy")
    filter_horizontal = ("amenities",)
    inlines = [PropertyMediaInline]
    readonly_fields = ("CreatedTs", "ModifiedTs")



@admin.register(PropertyMedia)
class PropertyMediaAdmin(admin.ModelAdmin):
    list_display = ("id", "property", "media_type", "title", "is_cover", "IsActive", "CreatedTs")
    list_filter = ("media_type", "is_cover", "IsActive")
    search_fields = ("title", "property__property_name")
    autocomplete_fields = ("property",)


# ---------------------------------------------------------------------------
# Leads / enquiries
# ---------------------------------------------------------------------------

@admin.register(AlphaData)
class AlphaDataAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = (
        "id", "customer_name", "customer_mobile", "customer_email",
        "company", "property", "customer_preference", "IsActive", "CreatedTs",
    )
    list_filter = ("IsActive", "company", "customer_preference", "customer_transaction_type", "DataSource")
    search_fields = ("customer_name", "customer_mobile", "customer_email")
    autocomplete_fields = (
        "DataSource", "company", "property", "company_root", "ImportTrack",
        "CreatedBy", "ModifiedBy", "InsertedBy",
    )


@admin.register(Customer)
class CustomerAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "customer_name",
        "customer_mobile",
        "customer_email",
        "company",
        "property",
        "customer_budget",
        "customer_preference",
        "customer_transaction_type",
        "IsActive",
        "CreatedTs",
    )
    list_filter = (
        "IsActive",
        "company",
        "customer_preference",
        "customer_transaction_type",
        "DataSource",
    )
    search_fields = (
        "customer_name",
        "customer_mobile",
        "customer_email",
        "preference_other",
        "customer_remarks",
    )
    autocomplete_fields = (
        "DataSource",
        "company",
        "property",
        "company_root",
        "ImportTrack",
        "CreatedBy",
        "ModifiedBy",
        "InsertedBy",
    )
    readonly_fields = ("CreatedTs", "ModifiedTs")
    fieldsets = (
        ("Customer Identity & Login Credentials", {
            "fields": ("customer_name", "customer_mobile", "customer_email", "password", "IsActive")
        }),
        ("Preferences & Financials", {
            "fields": (
                "customer_budget",
                "customer_preference",
                "preference_other",
                "customer_transaction_type",
                "customer_remarks",
            )
        }),
        ("Associated Company & Property", {
            "fields": ("company", "property", "company_root")
        }),
        ("Source & Audit Trail", {
            "fields": ("DataSource", "ImportTrack", "CreatedBy", "ModifiedBy", "InsertedBy", "CreatedTs", "ModifiedTs")
        }),
    )

    def save_model(self, request, obj, form, change):
        if 'password' in form.changed_data:
            raw_pwd = form.cleaned_data.get('password')
            if raw_pwd:
                obj.password = raw_pwd
        super().save_model(request, obj, form, change)



@admin.register(DirectEnquiry)
class DirectEnquiryAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = (
        "id", "customer_name", "customer_mobile", "customer_email",
        "company", "property_field", "transaction_type", "IsActive", "CreatedTs",
    )
    list_filter = ("IsActive", "company", "preference", "transaction_type", "DataSource")
    search_fields = ("customer_name", "customer_mobile", "customer_email")
    autocomplete_fields = (
        "DataSource", "company", "property_field",
        "CreatedBy", "ModifiedBy", "InsertedBy",
    )



# ---------------------------------------------------------------------------
# Assignment / attend / status
# ---------------------------------------------------------------------------

class AssignmentHistoryInline(admin.TabularInline):
    model = AssignmentHistory
    extra = 0
    readonly_fields = ("History", "created_at")
    can_delete = False


class AttendInline(admin.TabularInline):
    model = Attend
    extra = 0
    fields = ("AttendDateTime", "Status", "StatusRemark", "AttendBy")


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ("id", "alpha_data", "assign_to", "assign_by", "is_active", "assign_ts")
    list_filter = ("is_active",)
    search_fields = ("alpha_data__customer_name", "alpha_data__customer_mobile")
    autocomplete_fields = ("alpha_data", "assign_to", "assign_by")
    inlines = [AttendInline, AssignmentHistoryInline]


@admin.register(AssignmentHistory)
class AssignmentHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "Assignment", "created_at")
    search_fields = ("History",)
    autocomplete_fields = ("Assignment",)


@admin.register(StatusMaster)
class StatusMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "Status", "IsActive", "CreatedTs")
    list_filter = ("IsActive",)
    search_fields = ("Status",)


@admin.register(SubStatusMaster)
class SubStatusMasterAdmin(admin.ModelAdmin):
    list_display = ("id", "SubStatus", "IsActive", "CreatedTs")
    list_filter = ("IsActive",)
    search_fields = ("SubStatus",)


@admin.register(Attend)
class AttendAdmin(admin.ModelAdmin):
    list_display = ("id", "Assignment", "AttendDateTime", "Status", "ConfirmValue", "AttendBy")
    list_filter = ("Status",)
    search_fields = ("Assignment__alpha_data__customer_name", "StatusRemark")
    autocomplete_fields = ("Assignment", "Status", "ConfirmSubStatus", "InterestedSubStatus", "AttendBy")


@admin.register(AttendHistory)
class AttendHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "Attend", "Timestamp")
    search_fields = ("History",)
    autocomplete_fields = ("Attend",)