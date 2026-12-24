from django.db import models
from dateutil.relativedelta import relativedelta
from datetime import date
from django.core.exceptions import ValidationError


class RentalRenewal(models.Model):

    property = models.ForeignKey(
        "core.Property",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    manual_property_name = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    tenant_name = models.CharField(max_length=200)
    tenant_mobile = models.CharField(max_length=50)

    owner_name = models.CharField(max_length=200)
    owner_mobile = models.CharField(max_length=50)

    start_date = models.DateField()
    total_months = models.PositiveIntegerField()

    end_date = models.DateField(blank=True, null=True)

    agent = models.ForeignKey(
        "core.Company",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rentals"
    )

    company = models.ForeignKey(
        "core.Company",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="rental_renewals",
        verbose_name="Tenant/Company"
    )

    agent_mobile = models.CharField(max_length=20)

    remarks = models.TextField(blank=True)

    # -------------------------------
    # GENERIC FIELDS
    # -------------------------------
    generic_text1 = models.CharField(max_length=255, blank=True, null=True)
    generic_text2 = models.CharField(max_length=255, blank=True, null=True)
    generic_text3 = models.CharField(max_length=255, blank=True, null=True)

    generic_number1 = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    generic_number2 = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    generic_date1 = models.DateField(blank=True, null=True)
    generic_date2 = models.DateField(blank=True, null=True)

    generic_boolean1 = models.BooleanField(default=False)

    generic_textarea1 = models.TextField(blank=True, null=True)
    generic_textarea2 = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)


    # ✅ Auto-calculate end date
    def save(self, *args, **kwargs):
        if self.start_date and self.total_months:
            self.end_date = self.start_date + relativedelta(months=self.total_months)
        super().save(*args, **kwargs)

    # ✅ Validation (Important)
    def clean(self):
        if not self.property and not self.manual_property_name:
            raise ValidationError("Please select a property or enter property name.")

    # ✅ Safe due check
    def is_due(self):
        if self.end_date:
            return self.end_date <= date.today()
        return False

    def days_remaining(self):
        if self.end_date:
            return (self.end_date - date.today()).days
        return None

    def property_display(self):
        if self.property:
            return self.property.property_name
        return self.manual_property_name

    def __str__(self):
        return f"{self.property_display()} - {self.tenant_name}"  


# models.py

class RentalDocument(models.Model):

    rental = models.ForeignKey(
        RentalRenewal,
        on_delete=models.CASCADE,
        related_name="documents"
    )

    file_url = models.TextField(blank=True, null=True)
    file_name = models.CharField(max_length=255, blank=True, null=True)
    drive_file_id = models.CharField(max_length=255, blank=True, null=True)  # <-- new

    created_at = models.DateTimeField(auto_now_add=True)

class RentalComment(models.Model):

    rental = models.ForeignKey(
        RentalRenewal,
        on_delete=models.CASCADE,
        related_name="comments"
    )

    comment = models.TextField()

    commented_by = models.ForeignKey(
        "core.UserMaster",
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Comment - Rental #{self.rental_id}"
