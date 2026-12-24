from django.contrib import admin
from core.admin import TenantAdminMixin
from .models import RentalRenewal, RentalDocument, RentalComment


class RentalDocumentInline(admin.TabularInline):
    model = RentalDocument
    extra = 1


class RentalCommentInline(admin.TabularInline):
    model = RentalComment
    extra = 1


@admin.register(RentalRenewal)
class RentalRenewalAdmin(TenantAdminMixin, admin.ModelAdmin):
    list_display = (
        "id", "tenant_name", "tenant_mobile", "owner_name", "owner_mobile",
        "company", "agent", "start_date", "end_date", "total_months", "created_at"
    )
    list_filter = ("company", "agent", "start_date", "end_date")
    search_fields = ("tenant_name", "tenant_mobile", "owner_name", "owner_mobile", "remarks")
    autocomplete_fields = ("property", "agent", "company")
    inlines = [RentalDocumentInline, RentalCommentInline]
