from django.db.models.signals import post_save, post_delete
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from django.dispatch import receiver
from django.utils import timezone
from django.utils.text import slugify
from django.db import models
import pandas as pd

User = get_user_model()
def clean_str(value):
    """Helper function to clean string values"""
    if pd.isna(value) or value is None:
        return ""
    return str(value).strip()

class RoleMaster(models.Model):
    RoleTitle = models.CharField(max_length=64)
    RoleDescription = models.CharField(max_length=128)
    Remark = models.CharField(max_length=64, blank=True)
    IsActive = models.BooleanField(default=True)

    CanAccessCore = models.BooleanField(default=False)
    CanAccessMaster = models.BooleanField(default=False)
    CanAccessRoleModule = models.BooleanField(default=False)
    CanAccessUserModule = models.BooleanField(default=False)
    CanAccessAssignment = models.BooleanField(default=False)
    CanAccessMonitor = models.BooleanField(default=False)
    CanAccessSalesExecutive = models.BooleanField(default=False)  # New field
    CanAccessAssociationChamber = models.BooleanField(default=False)
    
    CreatedBy = models.IntegerField()
    ModifiedBy = models.IntegerField()
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.RoleTitle

class UserMaster(models.Model):
    UserName = models.CharField(max_length=128)
    Email = models.CharField(max_length=256, unique=True)
    Password = models.CharField(max_length=128)  # Store HEX password
    IsResetRequired = models.BooleanField(default=True)
    LastRestTS = models.DateTimeField(null=True, blank=True)
    PrimaryContact = models.BigIntegerField()
    SecondaryContact = models.BigIntegerField(null=True, blank=True)
    Designation = models.CharField(max_length=128)
    UserRole = models.ForeignKey(RoleMaster, on_delete=models.CASCADE)
    company = models.ForeignKey('Company', on_delete=models.SET_NULL, null=True, blank=True, related_name='users', verbose_name="Company/Tenant")
    Remark = models.CharField(max_length=64, blank=True)
    IsActive = models.BooleanField(default=True)
    CreatedBy = models.IntegerField()
    ModifiedBy = models.IntegerField()
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.UserName 
    
class Topic(models.Model):
    TopicId = models.AutoField(primary_key=True)
    TopicTitle = models.CharField(max_length=64, unique=True)
    IsActive = models.BooleanField(default=False)
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)
    # CreatedBy
    # ModifiedBy

    class Meta:
        ordering = ["TopicTitle"]

    def __str__(self):
        return self.TopicTitle

class DataSource(models.Model):
    Id = models.AutoField(primary_key=True)
    DataSourceName = models.CharField(max_length=128)
    company = models.ForeignKey('Company', on_delete=models.SET_NULL, null=True, blank=True, related_name='datasources')
    Remark = models.CharField(max_length=128, null=True, blank=True)
    IsActive = models.BooleanField(default=True)
    CreatedBy = models.ForeignKey(UserMaster, related_name='datasource_created_by', on_delete=models.SET_NULL, null=True)
    ModifiedBy = models.ForeignKey(UserMaster, related_name='datasource_modified_by', on_delete=models.SET_NULL, null=True)
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["DataSourceName"]
        unique_together = [('DataSourceName', 'company')]

    def __str__(self):
        return self.DataSourceName

class Campaign(models.Model):
    Id = models.AutoField(primary_key=True)
    Topic = models.ForeignKey(Topic, on_delete=models.CASCADE)
    CampaignTitle = models.CharField(max_length=128)
    company = models.ForeignKey('Company', on_delete=models.SET_NULL, null=True, blank=True, related_name='campaigns')
    FromDate = models.DateField()
    ToDate = models.DateField()
    Remark = models.CharField(max_length=128, null=True, blank=True)
    IsActive = models.BooleanField(default=True)
    CreatedBy = models.ForeignKey(UserMaster, related_name='campaign_created_by', on_delete=models.SET_NULL, null=True)
    ModifiedBy = models.ForeignKey(UserMaster, related_name='campaign_modified_by', on_delete=models.SET_NULL, null=True)
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['CampaignTitle']

    def __str__(self):
        return self.CampaignTitle
    
class ImportTrack(models.Model):
    DataSource = models.ForeignKey(DataSource, on_delete=models.SET_NULL, null=True)
    Campaign = models.ForeignKey(Campaign, on_delete=models.SET_NULL, null=True)
    Topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True)
    company = models.ForeignKey('Company', on_delete=models.SET_NULL, null=True, blank=True, related_name='import_tracks')
    ImportFileName = models.FileField(upload_to='import_files/')
    Remark = models.CharField(max_length=128, blank=True, null=True)
    IsActive = models.BooleanField(default=True)

    CreatedBy = models.ForeignKey('UserMaster', on_delete=models.SET_NULL, null=True, related_name="import_created_by")
    ModifiedBy = models.ForeignKey('UserMaster', on_delete=models.SET_NULL, null=True, related_name="import_modified_by")

    CreatedTs = models.DateTimeField(auto_now_add=True)  # ✅ Correct field name
    ModifiedTs = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.ImportFileName.name}"
 
class SectorMaster(models.Model):
    Sector = models.CharField(max_length=100)
    IsActive = models.BooleanField(default=True)
    CreatedBy = models.ForeignKey('UserMaster', on_delete=models.SET_NULL, null=True, related_name='sector_created_by')
    ModifiedBy = models.ForeignKey('UserMaster', on_delete=models.SET_NULL, null=True, related_name='sector_modified_by')
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.Sector

class LeadProposal(models.Model):
    LeadProposalTitle = models.CharField(max_length=255)

    def __str__(self):
        return self.LeadProposalTitle


# models.py - add these models after your existing models
class Amenity(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, blank=True, null=True)
    IsActive = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Company(models.Model):
    CompanyName = models.CharField(max_length=255, unique=True)
    subdomain = models.CharField(max_length=100, unique=True, null=True, blank=True, help_text="Subdomain identifier for multi-tenant isolation")
    custom_domain = models.CharField(max_length=255, unique=True, null=True, blank=True)
    logo = models.ImageField(upload_to='company_logos/', null=True, blank=True)
    CompanyWebsite = models.URLField(blank=True, null=True)
    CompanySector = models.CharField(max_length=255, blank=True, null=True)
    CompanyContactNo = models.CharField(
            max_length=15,
            blank=True,
            null=True
        )
    CompanyEmail = models.EmailField(blank=True, null=True)
    CompanyAddress = models.TextField(blank=True, null=True)
    primary_color = models.CharField(max_length=7, default='#0d6efd', blank=True, null=True)
    secondary_color = models.CharField(max_length=7, default='#6c757d', blank=True, null=True)
    about_text = models.TextField(blank=True, null=True)

    @property
    def whatsapp_no(self):
        return self.CompanyContactNo or ''

    @property
    def website_template(self):
        if self.CompanySector and self.CompanySector.startswith('tpl:'):
            return self.CompanySector.replace('tpl:', '').strip()
        return 'template_1'

    @website_template.setter
    def website_template(self, value):
        self.CompanySector = f"tpl:{value}"

    PROVISIONING_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Provisioning', 'Provisioning'),
        ('Active', 'Active'),
        ('Failed', 'Failed'),
        ('Suspended', 'Suspended'),
    ]
    provisioning_status = models.CharField(max_length=20, choices=PROVISIONING_STATUS_CHOICES, default='Active')
    IsActive = models.BooleanField(default=True)
    
    # Audit fields
    CreatedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='company_created_by')
    ModifiedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='company_modified_by')
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.subdomain and self.CompanyName:
            from django.utils.text import slugify
            base_slug = slugify(self.CompanyName)
            slug = base_slug or "company"
            counter = 1
            while Company.objects.filter(subdomain=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.subdomain = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.CompanyName

from django.db.models.signals import post_save
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from django.dispatch import receiver
from django.utils import timezone
from django.db import models
from datetime import timedelta
import pandas as pd

User = get_user_model()

def clean_str(value):
    """Helper function to clean string values"""
    if pd.isna(value) or value is None:
        return ""
    return str(value).strip()

# ... (keep all your existing models until Property)

class Property(models.Model):
    drive_folder_id = models.CharField(max_length=255, blank=True, null=True)

    PROPERTY_CATEGORY_CHOICES = [
        ('residential', 'Residential'),
        ('commercial', 'Commercial'),
        ('land', 'Land'),
    ]
    
    PROPERTY_SUB_TYPE_CHOICES = [
        ('flat', 'Flat'),
        ('villa', 'Villa'),
        ('plot', 'Plot'),
        ('office', 'Office'),
        ('shop', 'Shop'),
        ('warehouse', 'Warehouse'),
    ]
    
    TRANSACTION_TYPE_CHOICES = [
        ('Sale', 'Sale'),
        ('Rent', 'Rent'),
        ('Rent+Sale', 'Rent+Sale'),
        ('Lease', 'Lease'),
    ]
    
    PROJECT_TYPE_CHOICES = [
        ('standalone', 'Standalone'),
        ('society', 'Society'),
        ('builder_project', 'Builder Project'),
    ]
    
    SALES_STATUS_CHOICES = [
        ('pre_launch', 'Pre Launch'),
        ('open', 'Open'),
        ('on_hold', 'On Hold'),
        ('sold_out', 'Sold Out'),
    ]
    
    # Unit-related choices (moved from PropertyUnit)
    UNIT_TYPE_CHOICES = [
        ('1BHK', '1 BHK'),
        ('2BHK', '2 BHK'),
        ('3BHK', '3 BHK'),
        ('4BHK', '4 BHK'),
        ('studio', 'Studio'),
        ('penthouse', 'Penthouse'),
        ('duplex', 'Duplex'),
        ('office', 'Office'),
        ('shop', 'Shop'),
        ('warehouse', 'Warehouse'),
        ('plot', 'Plot'),
    ]
    
    FURNISHING_STATUS_CHOICES = [
        ('unfurnished', 'Unfurnished'),
        ('semi', 'Semi Furnished'),
        ('fully', 'Fully Furnished'),
    ]
    
    AVAILABILITY_STATUS_CHOICES = [
        ('available', 'Available'),
        ('blocked', 'Blocked'),
        ('sold', 'Sold'),
        ('rented', 'Rented'),
        ('reserved', 'Reserved'),
    ]
    
    # Basic Property Info
    property_code = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )
    property_name = models.CharField(max_length=255)
    property_category = models.CharField(
        max_length=20,
        choices=PROPERTY_CATEGORY_CHOICES,
        default='residential'
    )
    property_sub_type = models.CharField(
        max_length=20,
        choices=PROPERTY_SUB_TYPE_CHOICES,
        default='flat'
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPE_CHOICES,
        default='sale'
    )
    project_type = models.CharField(
        max_length=20,
        choices=PROJECT_TYPE_CHOICES,
        null=True,
        blank=True
    )
    sales_status = models.CharField(
        max_length=20,
        choices=SALES_STATUS_CHOICES,
        default='open'
    )
    
    # Unit Info (merged from PropertyUnit)
    unit_type = models.CharField(
        max_length=50, 
        choices=UNIT_TYPE_CHOICES,
        default='2BHK'
    )
    floor_number = models.IntegerField(default=1)
    bedrooms = models.IntegerField(default=2)
    bathrooms = models.IntegerField(default=2)
    balconies = models.IntegerField(default=1)
    car_parking = models.IntegerField(default=1)
    furnishing_status = models.CharField(
        max_length=20, 
        choices=FURNISHING_STATUS_CHOICES, 
        default='unfurnished'
    )
    availability_status = models.CharField(
        max_length=20, 
        choices=AVAILABILITY_STATUS_CHOICES, 
        default='available'
    )
    
    # Unit pricing fields (moved from PropertyPricing)
    price = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    price_per_sqft = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    maintenance_charges = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    security_deposit = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    price_negotiable = models.BooleanField(default=False)
    
    # Unit area fields (moved from PropertyArea)
    super_builtup_area = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    builtup_area = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    carpet_area = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        null=True, 
        blank=True
    )
    area_unit = models.CharField(
        max_length=10, 
        choices=[('sqft', 'Square Feet'), ('sqm', 'Square Meters')], 
        default='sqft'
    )
    
    # Reservation fields
    reserved_for = models.ForeignKey(
        'AlphaData', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='reserved_properties'
    )
    reserved_until = models.DateTimeField(null=True, blank=True)
    reserved_by = models.ForeignKey(
        UserMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='reservations_made'
    )
    
    # Company relationship
    company = models.ForeignKey(
        'Company', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='properties',
        verbose_name="Company"
    )
    
    # Other fields
    crm_visibility = models.BooleanField(default=True)
    website_slug = models.CharField(max_length=255, blank=True, null=True)
    custom_domain = models.CharField(max_length=255, blank=True, null=True)
    IsActive = models.BooleanField(default=True)
    
    # Audit fields
    CreatedBy = models.ForeignKey(
        UserMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='property_created_by'
    )
    ModifiedBy = models.ForeignKey(
        UserMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name='property_modified_by'
    )
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)
    

    # ==========================
    # Location Intelligence
    # ==========================
    city = models.CharField(max_length=100, default='NA', blank=True)
    locality = models.CharField(max_length=150, default='NA', blank=True)
    landmark = models.CharField(max_length=255, null=True, blank=True)
    pincode = models.CharField(max_length=10, null=True, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    OWNERSHIP_TYPE_CHOICES = [
    ('owner', 'Owner'),
    ('builder', 'Builder'),
    ('broker', 'Broker'),
    ]

    POSSESSION_STATUS_CHOICES = [
        ('ready', 'Ready to Move'),
        ('under_construction', 'Under Construction'),
    ]
    # ==========================
    # Ownership & Legal
    # ==========================
   
    ownership_type = models.CharField(
        max_length=20,
        choices=OWNERSHIP_TYPE_CHOICES,
        default='owner',
        null=True,
        blank=True        
    )

    rera_number = models.CharField(
        max_length=50, blank=True, null=True
    )

    possession_status = models.CharField(
        max_length=30,
        choices=POSSESSION_STATUS_CHOICES,
        default='ready',
        null=True,
        blank=True
        
    )

    possession_date = models.DateField(
        null=True, blank=True
    )
    
    amenities = models.ManyToManyField(
        Amenity,
        blank=True,
        related_name='properties'
    )
    # ==========================
    # Descriptions
    # ==========================
    short_description = models.CharField(
        max_length=255, blank=True, null=True
    )

    detailed_description = models.TextField(
        blank=True, null=True
    )
    # ==========================
    # Property Contact Details
    # ==========================    
    contact_name = models.CharField(max_length=150, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=20, blank=True)

    # optional but useful
    contact_whatsapp = models.CharField(max_length=20, blank=True)
    # ==========================
    # Property Broucher Details
    # ==========================  
    brochure_drive_file_id = models.CharField(max_length=255, blank=True, null=True)    
    brochure_drive_url = models.URLField(
    blank=True,
    null=True,
    help_text="Google Drive brochure link (PDF / Doc / PPT)"
    )
    
    class Meta:
        ordering = ['-CreatedTs']
        verbose_name = 'Property'
        verbose_name_plural = 'Properties'
    
    def __str__(self):
        return f"{self.property_code} - {self.property_name} - {self.unit_type}"

    def save(self, *args, **kwargs):
        if not self.property_code:
            last_property = Property.objects.order_by('-id').first()
            last_id = last_property.id if last_property else 0
            self.property_code = f"PROP-{last_id + 1:04d}"

        if not self.website_slug:
            self.website_slug = slugify(f"{self.property_name}-{self.property_code}")

        super().save(*args, **kwargs)
    
    def reserve_for_customer(self, customer, userMaUserMaster, days=7):
        """Reserve this property for a customer"""
        if self.availability_status == 'sold' or self.availability_status == 'rented':
            return False, "Property is already sold/rented"
        
        if self.availability_status == 'reserved' and self.reserved_for != customer:
            return False, "Property is already reserved for another customer"
        
        self.availability_status = 'reserved'
        self.reserved_for = customer
        self.reserved_by = user
        self.reserved_until = timezone.now() + timedelta(days=days)
        self.save()
        
        return True, f"Property reserved successfully until {self.reserved_until.strftime('%d %b %Y')}"
    
    def release_reservation(self):
        """Release the reservation on this property"""
        if self.availability_status == 'reserved':
            self.availability_status = 'available'
            self.reserved_for = None
            self.reserved_by = None
            self.reserved_until = None
            self.save()
            return True, "Reservation released successfully"
        return False, "No active reservation to release"
    
    def extend_reservation(self, days=7):
        """Extend the reservation period"""
        if self.availability_status == 'reserved' and self.reserved_until:
            self.reserved_until = self.reserved_until + timedelta(days=days)
            self.save()
            return True, f"Reservation extended until {self.reserved_until.strftime('%d %b %Y')}"
        return False, "Cannot extend reservation"
    
    def get_reservation_status(self):
        """Get reservation status message"""
        if self.availability_status != 'reserved':
            return None
        
        if not self.reserved_until:
            return "Reserved (no expiry date)"
        
        now = timezone.now()
        if self.reserved_until > now:
            days_left = (self.reserved_until - now).days
            hours_left = (self.reserved_until - now).seconds // 3600
            return f"Reserved - Expires in {days_left} days, {hours_left} hours"
        else:
            return "Reservation expired"
    
    def is_available(self):
        """Check if property is available for reservation"""
        return self.availability_status == 'available'
    
    def get_price_display(self):
        """Get formatted price display"""
        if self.price:
            return f"₹{self.price:,.2f}"
        return "Price not set"
    
    def get_area_display(self):
        """Get formatted area display"""
        if self.super_builtup_area:
            return f"{self.super_builtup_area} {self.area_unit}"
        return "Area not set"
    def get_share_url(self):
        from django.urls import reverse
        return reverse('core:property_share', kwargs={'slug': self.website_slug})        

class PropertyMedia(models.Model):
    drive_file_id = models.CharField(max_length=255, blank=True, null=True)
    MEDIA_TYPE_CHOICES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('doc', 'Document'),
    ]

    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='media'
    )

    media_type = models.CharField(
        max_length=10,
        choices=MEDIA_TYPE_CHOICES
    )

    title = models.CharField(max_length=255, blank=True)
    google_drive_url = models.URLField()
    is_cover = models.BooleanField(default=False)
    IsActive = models.BooleanField(default=True)

    CreatedTs = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_cover', '-CreatedTs']

    def __str__(self):
        return f"{self.property.property_name} - {self.media_type}"
    
    def get_preview_url(self):
        """
        Returns preview URL for property media (local media storage or external link).
        """
        if not self.google_drive_url:
            return ""

        url = str(self.google_drive_url).strip()

        if 'drive.google.com' in url:
            if '/file/d/' in url:
                file_id = url.split('/file/d/')[1].split('/')[0]
                return f"https://lh3.googleusercontent.com/d/{file_id}"
            elif 'id=' in url:
                file_id = url.split('id=')[1].split('&')[0]
                return f"https://lh3.googleusercontent.com/d/{file_id}"
            return url

        if not url.startswith('/') and not url.startswith('http://') and not url.startswith('https://'):
            return f"/{url}"

        return url

class AlphaData(models.Model):
    DataSource = models.ForeignKey(DataSource, on_delete=models.SET_NULL, null=True, blank=True)
    DataGenerationTs = models.DateTimeField(auto_now_add=True)
    is_test = models.BooleanField(default=False, db_index=True)

    # Customer information
    customer_name = models.CharField(max_length=255, blank=True, null=True)
    customer_email = models.EmailField(blank=True, null=True)
    customer_mobile = models.CharField(max_length=30, blank=True, null=True)
 # ===== Customer Preference & Budget =====
    customer_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    PREFERENCE_CHOICES = [
        ('Residential', 'Residential'),
        ('Commercial', 'Commercial'),
        ('Other', 'Other'),
    ]

    customer_preference = models.CharField(
        max_length=50,
        choices=PREFERENCE_CHOICES,
        null=True,
        blank=True
    )

    preference_other = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )
    # models.py — inside AlphaData class, near customer_preference
    customer_transaction_type = models.CharField(
        max_length=20,
        choices=[
            ('Sale', 'Sale'),
            ('Rent', 'Rent'),
            ('Rent+Sale', 'Rent+Sale'),
            ('Lease', 'Lease'),
        ],
        null=True,
        blank=True
    )

    customer_remarks = models.TextField(
        null=True,
        blank=True
    )

    password = models.CharField(
        max_length=256,
        null=True,
        blank=True,
        help_text="Encrypted password for customer portal login"
    )

    def set_password(self, raw_password):
        if raw_password:
            self.password = raw_password

    def check_password(self, raw_password):
        if not self.password or not raw_password:
            return False
        import hashlib
        hashed = hashlib.sha256(raw_password.encode('utf-8')).hexdigest()
        return self.password == raw_password or self.password == hashed

    
    # Property connections (updated - no property_unit)
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name='alpha_data')
    property = models.ForeignKey(Property, on_delete=models.SET_NULL, null=True, blank=True, related_name='alpha_data')
    
    company_root = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='related_persons'
    )
    
    # Tracking
    ImportTrack = models.ForeignKey(ImportTrack, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Status fields
    IsActive = models.BooleanField(default=True)
    
    # Reservation fields
    # is_reserved = models.BooleanField(default=False)
    # reservation_expiry = models.DateTimeField(null=True, blank=True)
    
    # Audit fields
    CreatedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, blank=True, related_name="alphadata_created_by")
    ModifiedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, blank=True, related_name="alphadata_modified_by")
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)
    InsertedBy = models.ForeignKey(
        UserMaster, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='inserted_alphadata'
    )
    
    class Meta:
        verbose_name = 'Alpha Data'
        verbose_name_plural = 'Alpha Data'
    
    def __str__(self):
        return self.customer_name or f"AlphaData #{self.id}"
    
    
    def release_property_unit(self):
        """Release the reserved property"""
        if self.property and self.property.reserved_for == self:
            success, message = self.property.release_reservation()
            if success:
                self.property = None
                self.is_reserved = False
                self.reservation_expiry = None
                self.save()
            return success, message
        return False, "No property to release"
    
    def extend_reservation(self, days=7):
        """Extend the reservation on assigned property"""
        if self.property and self.property.reserved_for == self:
            success, message = self.property.extend_reservation(days)
            if success:
                self.reservation_expiry = self.property.reserved_until
                self.save()
            return success, message
        return False, "No active reservation to extend"
    
    def get_reservation_status(self):
        """Get reservation status"""
        if self.property and self.property.reserved_for == self:
            return self.property.get_reservation_status()
        return None
    
    def get_last_status(self):
        """Get the last status from assignment"""
        from .models import Assignment, Attend
        try:
            assignment = self.assignment_set.first()
            if assignment:
                latest_attend = Attend.objects.filter(Assignment=assignment).order_by('-AttendDateTime').first()
                if latest_attend:
                    return {
                        'status': latest_attend.Status.Status if latest_attend.Status else None,
                        'sub_status': latest_attend.ConfirmSubStatus.SubStatus if latest_attend.ConfirmSubStatus else None,
                        'value': latest_attend.ConfirmValue,
                        'timestamp': latest_attend.AttendDateTime,
                        'reminder_date': latest_attend.ReminderDate,   # NEW
                    }
        except:
            pass
        return None

    def get_direct_enquiry(self):
        """
        Fetch related DirectEnquiry using customer_mobile
        """
        return DirectEnquiry.objects.filter(
            customer_mobile=self.customer_mobile
        ).first()


class Customer(AlphaData):
    """
    Proxy model for Customer management in Admin panel.
    Represents all existing and future customers across the CRM system.
    """
    class Meta:
        proxy = True
        verbose_name = 'Customer'
        verbose_name_plural = 'Customers'


# models.py - Complete DirectEnquiry model with all validations
from django.db import models, transaction
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db.models import Q

from django.db import models, transaction
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.db.models import Q
import json

class DirectEnquiry(models.Model):
    """
    Direct Enquiry Model with Customer, Company and Property integration
    One customer can have only one property per company
    """
    
    DataSource = models.ForeignKey(DataSource, on_delete=models.SET_NULL, null=True)
    
    # models.py — add to DirectEnquiry
    IsActive = models.BooleanField(default=True)
    is_test = models.BooleanField(default=False, db_index=True)
    # Customer information
    customer_name = models.CharField(
        max_length=255, 
        blank=True, 
        null=True,
        verbose_name="Customer Name"
    )
    
    customer_email = models.EmailField(
        blank=True, 
        null=True,
        verbose_name="Email Address"
    )
    
    customer_mobile = models.CharField(
        max_length=30,
        blank=False,
        null=False,
        db_index=True,   # ✅ keep fast search
        verbose_name="Mobile Number",
        help_text="10-digit mobile number"
    )
    
    # Company and Property fields
    company = models.ForeignKey(
        'Company', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='direct_enquiries',
        verbose_name="Company"
    )
    
    # Note: Don't name this 'property' as it conflicts with Python's property()
    property_field = models.ForeignKey(
        'Property', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='direct_enquiries',
        verbose_name="Property"
    )
    
    # Audit fields
    CreatedBy = models.ForeignKey(
        UserMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        related_name="direct_enquiry_created_by"
    )
    
    InsertedBy = models.ForeignKey(
        UserMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='direct_enquiry_inserted_by'
    )
    
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedBy = models.ForeignKey(
        UserMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='direct_enquiry_modified_by'
    )
    ModifiedTs = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Direct Enquiry'
        verbose_name_plural = 'Direct Enquiries'
        ordering = ['-CreatedTs']
        '''
        constraints = [
            # Ensure one mobile number has only one active enquiry
            models.UniqueConstraint(
                fields=['customer_mobile'],
                condition=Q(property_field__isnull=False),
                name='unique_mobile_with_property'
            ),
            # Ensure one property is assigned to only one mobile
            models.UniqueConstraint(
                fields=['property_field'],
                condition=Q(property_field__isnull=False),
                name='unique_property_assignment'
            ),
        ]
        '''
        indexes = [
            models.Index(fields=['customer_mobile']),
            models.Index(fields=['customer_email']),
            models.Index(fields=['company', 'property_field']),
        ]
   
    customer_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    PREFERENCE_CHOICES = [
        ('Residential', 'Residential'),
        ('Commercial', 'Commercial'),
        ('Other', 'Other'),
    ]

    preference = models.CharField(
        max_length=20,
        choices=PREFERENCE_CHOICES,
        null=True,
        blank=True
    )

    # models.py — inside DirectEnquiry class, near `preference`
    TRANSACTION_TYPE_CHOICES = [
        ('Sale', 'Sale'),
        ('Rent', 'Rent'),
        ('Rent+Sale', 'Rent+Sale'),
        ('Lease', 'Lease'),
    ]

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPE_CHOICES,
        null=True,
        blank=True,
        verbose_name="Transaction Type"
    )

    other_preference = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    remarks = models.TextField(
        null=True,
        blank=True
    )
    def __str__(self):
        return f"{self.customer_name or 'No Name'} - {self.customer_mobile}"
    
    def clean(self):
        """Validate the model data before saving"""
        super().clean()
        
        errors = {}
        
        # Mobile number validation
        if self.customer_mobile:
            # Remove any non-digit characters
            cleaned_mobile = ''.join(filter(str.isdigit, self.customer_mobile))
            if len(cleaned_mobile) != 10:
                errors['customer_mobile'] = "Mobile number must be 10 digits"
            else:
                self.customer_mobile = cleaned_mobile
        
        # Email validation (if provided)
        if self.customer_email and self.customer_email.strip():
            # Basic email format validation
            if '@' not in self.customer_email or '.' not in self.customer_email.split('@')[-1]:
                errors['customer_email'] = "Enter a valid email address"
        
        # Company-Property validation
        if self.property_field and self.company:
            if self.property_field.company != self.company:
                errors['property_field'] = f"Selected property does not belong to {self.company.CompanyName}"
        
        # Property availability check
        if self.property_field:
            # Skip check if editing and property hasn't changed
            if self.pk:
                try:
                    old_enquiry = DirectEnquiry.objects.get(pk=self.pk)
                    if old_enquiry.property_field == self.property_field:
                        # Same property, skip availability check
                        pass
                    else:
                        self._check_property_availability()
                except DirectEnquiry.DoesNotExist:
                    self._check_property_availability()
            else:
                self._check_property_availability()
        
        # Check for duplicate mobile with different customer name
        '''
        if self.customer_mobile and self.customer_name:
            duplicate = DirectEnquiry.objects.filter(
                customer_mobile=self.customer_mobile
            ).exclude(pk=self.pk).first()
            
            if duplicate and duplicate.customer_name != self.customer_name:
                errors['customer_mobile'] = f"This mobile is already registered with name: {duplicate.customer_name}"
        
        if errors:
            raise ValidationError(errors)
        '''
    
    def _check_property_availability(self):
        """Check if property is available for reservation"""
        if self.property_field.availability_status in ['sold', 'rented']:
            raise ValidationError(
                {'property_field': f"Property '{self.property_field.property_name}' is already {self.property_field.availability_status}"}
            )
        
        # Check if property is reserved for another customer
        if self.property_field.availability_status == 'reserved' and self.property_field.reserved_for:
            # Find if this customer already has an AlphaData record
            existing_customer = AlphaData.objects.filter(
                customer_mobile=self.customer_mobile,
                IsActive=True
            ).first()
            
            # If property is reserved for someone else
            if not existing_customer or self.property_field.reserved_for != existing_customer:
                raise ValidationError(
                    {'property_field': f"Property is already reserved for {self.property_field.reserved_for.customer_name}"}
                )
    
    def save(self, *args, **kwargs):
        """
        Save the enquiry with automatic:
        1. AlphaData creation/update
        2. Property reservation
        3. Assignment creation
        4. Status update
        """
        is_new = self.pk is None
        
        # Get old data if editing
        if not is_new:
            try:
                old_instance = DirectEnquiry.objects.get(pk=self.pk)
                old_property = old_instance.property_field
                old_company = old_instance.company
            except DirectEnquiry.DoesNotExist:
                old_property = None
                old_company = None
        else:
            old_property = None
            old_company = None
        
        # Use transaction for atomic operations
        with transaction.atomic():
            # Save the enquiry first
            super().save(*args, **kwargs)
            
            # 1. Handle AlphaData
            alpha_data = self._handle_alpha_data()
            
            # 2. Handle property changes
            self._handle_property_changes(alpha_data, old_property)
            
            # 3. Handle assignment and status
            self._handle_assignment_status(alpha_data)
            
            # 4. Update company in AlphaData if changed
            if old_company != self.company and self.company:
                alpha_data.company = self.company
                alpha_data.save()
    
    def _handle_alpha_data(self):
        """Create or update AlphaData record"""

        # Try to find existing AlphaData by mobile
        alpha_data = AlphaData.objects.filter(
            customer_mobile=self.customer_mobile,
            IsActive=True
        ).first()

        if alpha_data:
            # -----------------------------
            # UPDATE EXISTING RECORD
            # -----------------------------
            alpha_data.customer_name = self.customer_name
            alpha_data.customer_email = self.customer_email
            alpha_data.DataSource = self.DataSource
            alpha_data.company = self.company

            # ✅ NEW FIELDS
            alpha_data.customer_budget = self.customer_budget
            alpha_data.customer_preference = self.preference
            alpha_data.preference_other = self.other_preference
            alpha_data.customer_transaction_type = self.transaction_type   # NEW
            alpha_data.customer_remarks = self.remarks

            alpha_data.ModifiedBy = self.CreatedBy
            alpha_data.save()
            return alpha_data

        else:
            # -----------------------------
            # CREATE NEW RECORD
            # -----------------------------
            return AlphaData.objects.create(
                DataSource=self.DataSource,
                customer_name=self.customer_name,
                customer_email=self.customer_email,
                customer_mobile=self.customer_mobile,
                company=self.company,
                property=self.property_field,  # AlphaData uses `property`
                
                # ✅ NEW FIELDS
                customer_budget=self.customer_budget,
                customer_preference=self.preference,
                preference_other=self.other_preference,
                customer_remarks=self.remarks,
                customer_transaction_type=self.transaction_type,   # NEW

                IsActive=True,
                CreatedBy=self.CreatedBy,
                ModifiedBy=self.CreatedBy,
                InsertedBy=self.InsertedBy
            )
    
    def _handle_property_changes(self, alpha_data, old_property):
        """Handle property reservation and release"""
        # Release old property if changed
        if old_property and old_property != self.property_field:
            if old_property.reserved_for == alpha_data:
                old_property.availability_status = 'available'
                old_property.reserved_for = None
                old_property.reserved_by = None
                old_property.reserved_until = None
                old_property.save()
        
        # Reserve new property if selected
        if self.property_field and self.property_field != old_property:
            # Reserve property
            self.property_field.availability_status = 'reserved'
            self.property_field.reserved_for = alpha_data
            self.property_field.reserved_by = self.CreatedBy
            self.property_field.reserved_until = timezone.now() + timedelta(days=7)
            self.property_field.save()
            
            # Update AlphaData with property
            alpha_data.property = self.property_field
            alpha_data.save()
    def _handle_assignment_status(self, alpha_data):
        """Create assignment and create initial status only for a new assignment."""

        # Get existing assignment or create one
        assignment, created = Assignment.objects.get_or_create(
            alpha_data=alpha_data,
            defaults={
                'assign_to': self.CreatedBy,
                'assign_by': self.CreatedBy,
                'remark': (
                    f'Direct enquiry - '
                    f'{self.DataSource.DataSourceName if self.DataSource else "No source"}'
                ),
                'is_active': True
            }
        )

        # ---------------------------------------------------------
        # IMPORTANT:
        # Only create the initial "New Lead" Attend record when
        # the Assignment itself is newly created.
        # ---------------------------------------------------------
        if created:

            # Get or create "New Lead" status
            status, _ = StatusMaster.objects.get_or_create(
                Status='New Lead',
                defaults={
                    'IsActive': True,
                    'CreatedBy': self.CreatedBy,
                    'ModifiedBy': self.CreatedBy
                }
            )

            # Create initial Attend record
            attend = Attend.objects.create(
                Assignment=assignment,
                AttendDateTime=timezone.now(),
                Status=status,
                StatusRemark=self._get_status_remark(),
                AttendBy=self.CreatedBy
            )

            # Assignment history
            AssignmentHistory.objects.create(
                Assignment=assignment,
                History=self._get_history_text()
            )

        return assignment
    '''    
    def _handle_assignment_status(self, alpha_data):
        """Create or update assignment and status records"""
        # Create or get assignment
        assignment, created = Assignment.objects.get_or_create(
            alpha_data=alpha_data,
            defaults={
                'assign_to': self.CreatedBy,
                'assign_by': self.CreatedBy,
                'remark': f'Direct enquiry - {self.DataSource.DataSourceName if self.DataSource else "No source"}',
                'is_active': True
            }
        )
        
        # Get or create "New Lead" status
        status, _ = StatusMaster.objects.get_or_create(
            Status='New Lead',
            defaults={
                'IsActive': True,
                'CreatedBy': self.CreatedBy,
                'ModifiedBy': self.CreatedBy
            }
        )
        
        # Create or update attend record
        attend, attend_created = Attend.objects.get_or_create(
            Assignment=assignment,
            defaults={
                'AttendDateTime': timezone.now(),
                'Status': status,
                'StatusRemark': self._get_status_remark(),
                'AttendBy': self.CreatedBy
            }
        )
        
        if not attend_created:
            # Update existing attend record
            attend.AttendDateTime = timezone.now()
            attend.Status = status
            attend.StatusRemark = self._get_status_remark()
            attend.AttendBy = self.CreatedBy
            attend.save()
        
        attend = Attend.objects.create(
            Assignment=assignment,
            AttendDateTime=timezone.now(),
            Status=status,
            StatusRemark=self._get_status_remark(),
            AttendBy=self.CreatedBy
        )        
        # Create assignment history
        AssignmentHistory.objects.create(
            Assignment=assignment,
            History=self._get_history_text()
        )
        
        return assignment
    '''   
    def _get_status_remark(self):
        """Generate status remark text"""
        parts = []
        
        if self.customer_name:
            parts.append(f"Customer: {self.customer_name}")
        
        if self.company:
            parts.append(f"Company: {self.company.CompanyName}")
        
        if self.property_field:
            parts.append(f"Property: {self.property_field.property_name} (Reserved)")
        else:
            parts.append("Property: Not selected")
        
        if self.DataSource:
            parts.append(f"Source: {self.DataSource.DataSourceName}")
        
        return " | ".join(parts)
    
    def _get_history_text(self):
        """Generate history text for assignment"""
        action = "created" if self._state.adding else "updated"
        
        return f"""Direct Enquiry {action} by {self.CreatedBy.UserName}
Date: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}
Customer Details:
  • Name: {self.customer_name or 'Not provided'}
  • Mobile: {self.customer_mobile}
  • Email: {self.customer_email or 'Not provided'}
  • Company: {self.company.CompanyName if self.company else 'Not specified'}
  • Property: {self.property_field.property_name if self.property_field else 'Not specified'}
  • Property Status: {'RESERVED (Exclusive)' if self.property_field else 'Not reserved'}
  • Data Source: {self.DataSource.DataSourceName if self.DataSource else 'Not specified'}
  • Action: {action.upper()}
"""
    
    def get_reservation_info(self):
        """Get property reservation information"""
        if not self.property_field or not self.property_field.reserved_until:
            return None
        
        now = timezone.now()
        if self.property_field.reserved_until > now:
            days_left = (self.property_field.reserved_until - now).days
            return {
                'status': 'active',
                'until': self.property_field.reserved_until,
                'days_left': days_left,
                'message': f"Reserved for {days_left} more days"
            }
        else:
            return {
                'status': 'expired',
                'until': self.property_field.reserved_until,
                'message': "Reservation expired"
            }
    
    @property
    def has_active_reservation(self):
        """Check if enquiry has active property reservation"""
        info = self.get_reservation_info()
        return info and info['status'] == 'active'
    
    def release_property(self, user):
        """Release the reserved property"""
        if self.property_field and self.property_field.reserved_for:
            alpha_data = AlphaData.objects.filter(
                customer_mobile=self.customer_mobile,
                IsActive=True
            ).first()
            
            if alpha_data and self.property_field.reserved_for == alpha_data:
                self.property_field.availability_status = 'available'
                self.property_field.reserved_for = None
                self.property_field.reserved_by = None
                self.property_field.reserved_until = None
                self.property_field.save()
                
                # Update enquiry
                self.property_field = None
                self.save()
                
                # Create history
                AssignmentHistory.objects.create(
                    Assignment=Assignment.objects.filter(alpha_data=alpha_data).first(),
                    History=f"Property released by {user.UserName} on {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}"
                )
                
                return True
        
        return False
    
    def extend_reservation(self, days=7, user=None):
        """Extend property reservation"""
        if self.property_field and self.property_field.reserved_for:
            alpha_data = AlphaData.objects.filter(
                customer_mobile=self.customer_mobile,
                IsActive=True
            ).first()
            
            if alpha_data and self.property_field.reserved_for == alpha_data:
                self.property_field.reserved_until = timezone.now() + timedelta(days=days)
                if user:
                    self.property_field.reserved_by = user
                self.property_field.save()
                return True
        
        return False
    
    # Property getter to maintain compatibility with old code
    @property
    def property(self):
        """Get the property field (backward compatibility)"""
        return self.property_field
    
    @property.setter
    def property(self, value):
        """Set the property field (backward compatibility)"""
        self.property_field = value
    
    def get_property_display(self):
        """Get formatted property display"""
        if self.property_field:
            return f"{self.property_field.property_name} ({self.property_field.property_code})"
        return "No property selected"
    
    def get_company_display(self):
        """Get formatted company display"""
        if self.company:
            return self.company.CompanyName
        return "No company selected"
    
    def get_customer_summary(self):
        """Get customer summary"""
        return {
            'id': self.id,
            'name': self.customer_name,
            'mobile': self.customer_mobile,
            'email': self.customer_email,
            'company': self.get_company_display(),
            'property': self.get_property_display(),
            'has_reservation': self.has_active_reservation,
            'reservation_info': self.get_reservation_info(),
            'created': self.CreatedTs.strftime('%Y-%m-%d %H:%M'),
            'created_by': self.CreatedBy.UserName if self.CreatedBy else 'Unknown'
        }
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {
            'id': self.id,
            'customer_name': self.customer_name,
            'customer_email': self.customer_email,
            'customer_mobile': self.customer_mobile,
            'company_id': self.company.id if self.company else None,
            'company_name': self.company.CompanyName if self.company else None,
            'property_id': self.property_field.id if self.property_field else None,
            'property_name': self.property_field.property_name if self.property_field else None,
            'property_code': self.property_field.property_code if self.property_field else None,
            'data_source_id': self.DataSource.id if self.DataSource else None,
            'data_source_name': self.DataSource.DataSourceName if self.DataSource else None,
            'created_by_id': self.CreatedBy.id if self.CreatedBy else None,
            'created_by_name': self.CreatedBy.UserName if self.CreatedBy else None,
            'created_date': self.CreatedTs.isoformat(),
            'modified_date': self.ModifiedTs.isoformat(),
            'has_active_reservation': self.has_active_reservation
        }
    
    def to_json(self):
        """Convert model to JSON"""
        return json.dumps(self.to_dict(), indent=2, default=str)
    
    
class Assignment(models.Model):
    company = models.ForeignKey('Company', on_delete=models.SET_NULL, null=True, blank=True, related_name='assignments')
    alpha_data = models.ForeignKey(AlphaData, on_delete=models.CASCADE, null=True, blank=True)
    assign_to = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='assigned_tasks')
    assign_by = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='given_assignments')
    remark = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    assign_ts = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.alpha_data:
            return (
                f"{self.alpha_data.customer_name or 'No Name'} / "
                f"{self.alpha_data.company.CompanyName if self.alpha_data.company else 'No Company'} / "
                f"{self.alpha_data.customer_mobile or 'No Mobile'} / "
                f"{self.alpha_data.customer_email or 'No Email'}"
            )
        return f"Assignment ID {self.id}"

class AssignmentHistory(models.Model):
    Assignment = models.ForeignKey(Assignment, related_name='histories', on_delete=models.CASCADE)
    History = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)  # ✅ TEMPORARY default only

# models.py - StatusMaster model update करा
class StatusMaster(models.Model):
    Status = models.CharField(max_length=64, unique=True)  # unique=True add करा
    IsActive = models.BooleanField(default=True)
    CreatedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='status_created_by')
    ModifiedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='status_modified_by')
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.Status

class SubStatusMaster(models.Model):
    SubStatus = models.CharField(max_length=128)
    IsActive = models.BooleanField(default=True)
    CreatedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='substatus_created_by')
    ModifiedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='substatus_modified_by')
    CreatedTs = models.DateTimeField(auto_now_add=True)
    ModifiedTs = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.SubStatus
 
class Attend(models.Model):
    Assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='attend'
    )
    AttendDateTime = models.DateTimeField()
    
    # Status fields
    Status = models.ForeignKey(StatusMaster, on_delete=models.SET_NULL, null=True)
    StatusRemark = models.CharField(max_length=512, null=True, blank=True)
    
    # Confirm status fields
    ConfirmValue = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    ConfirmSubStatus = models.ForeignKey(
        SubStatusMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='confirm_attends'
    )
    
    # Interested status fields
    InterestedSubStatus = models.ForeignKey(
        SubStatusMaster, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='interested_attends'
    )
    ReminderDate = models.DateField(
        null=True, blank=True,
        help_text="Follow-up date entered by the user"
    )
    
    StatusTS = models.DateTimeField(auto_now=True)
    AttendBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True)
    
    # Comment out follow-up fields temporarily
    # needs_follow_up = models.BooleanField(default=False)
    # follow_up_date = models.DateTimeField(null=True, blank=True)
    # follow_up_notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Attend for {self.Assignment}"
    
     
class AttendHistory(models.Model):
    Attend = models.ForeignKey(Attend, on_delete=models.CASCADE)
    History = models.TextField()
    Timestamp = models.DateTimeField(default=now)

    def __str__(self):
        return f"History for {self.Attend}"   


class PropertySyncLog(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='sync_logs')
    external_crm_id = models.CharField(max_length=50, db_index=True)
    event_type = models.CharField(max_length=20, default='created')
    listing_state = models.CharField(
        max_length=20,
        choices=[('INCOMPLETE', 'Incomplete'), ('READY', 'Ready'), ('ACTIVE', 'Active')],
        default='INCOMPLETE'
    )
    sync_status = models.CharField(
        max_length=20,
        choices=[('PENDING', 'Pending'), ('PROCESSING', 'Processing'), ('SUCCESS', 'Success'), ('FAILED', 'Failed')],
        default='PENDING'
    )
    retry_count = models.IntegerField(default=0)
    last_error = models.TextField(blank=True, null=True)
    last_attempt_at = models.DateTimeField(null=True, blank=True)
    last_success_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Property Sync Log'
        verbose_name_plural = 'Property Sync Logs'

    def __str__(self):
        return f"Sync {self.external_crm_id} - {self.sync_status} ({self.listing_state})"


@receiver(post_delete, sender=Property)
def auto_delete_property_from_thf(sender, instance, **kwargs):
    """Automatically notifies Home First to remove/archive property when deleted from CRM."""
    from core.services.homefirst_sync import delete_property_from_thf
    code = instance.property_code or f"PROP-{instance.id:04d}"
    try:
        delete_property_from_thf(code)
    except Exception as e:
        pass



