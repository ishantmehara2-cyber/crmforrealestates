import os
from django.db import models
from core.models import UserMaster

from django.utils import timezone
from django.core.validators import RegexValidator
from django.db.models.signals import post_save
from django.dispatch import receiver

phone_regex = RegexValidator(
    regex=r'^\+?1?\d{9,15}$',
    message="Phone number must be entered in the format: '+999999999'."
)

class RawDataSource(models.Model):
    SOURCE_TYPE_CHOICES = [
        ('PURCHASED', 'Purchased Data'),
        ('VISITING_CARD', 'Visiting Card Data'),
        ('IMPORT_EXPORT', 'Import/Export Dumped Data'),
        ('ASSOCIATION', 'Association/Chamber Data'),
        ('RESEARCH', 'Research Data'),
        ('JOINT_EVENTS', 'JointsEventsData'),
    ]
    SourceTitle = models.CharField(max_length=255)
    SourceDescription = models.TextField(blank=True, null=True)
    SourceType = models.CharField(max_length=20, choices=SOURCE_TYPE_CHOICES, blank=True, null=True)

    def __str__(self):
        return f"{self.SourceTitle} ({self.get_SourceType_display()})"

class Segment(models.Model):
    SegmentTitle = models.CharField(max_length=255)

    def __str__(self):
        return self.SegmentTitle

class Subsegment(models.Model):
    Segment = models.ForeignKey(Segment, on_delete=models.CASCADE)
    SubsegmentTitle = models.CharField(max_length=128)

    def __str__(self):
        return self.SubsegmentTitle

class Designation(models.Model):
    Title = models.CharField(max_length=255)
    Level = models.IntegerField(choices=[(1, 'High'), (2, 'Medium'), (3, 'Low')])

    def __str__(self):
        return self.Title

class UtilityFileUpload(models.Model):
    FileName = models.FileField(upload_to='rawdata/')
    RawDataSource = models.ForeignKey('RawDataSource', on_delete=models.SET_NULL, null=True, blank=True)
    RowDataSourceDetails = models.CharField(max_length=512, blank=True, null=True)
    DataSourceFrom = models.ForeignKey('core.UserMaster', on_delete=models.SET_NULL, null=True, related_name='DataSourceFrom')
    UploadedBy = models.ForeignKey('core.UserMaster', on_delete=models.SET_NULL, null=True, related_name='UploadedBy')
    # DataSourceFrom = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='DataSourceFrom')
    # UploadedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, related_name='UploadedBy')
    UploadedTS = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        try:
            old = UtilityFileUpload.objects.get(pk=self.pk)
            if old.FileName and old.FileName != self.FileName:
                if os.path.isfile(old.FileName.path):
                    os.remove(old.FileName.path)
        except UtilityFileUpload.DoesNotExist:
            pass

        if not self.pk and not self.UploadedTS:
            self.UploadedTS = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return str(self.FileName)

class Country(models.Model):
    Name = models.CharField(max_length=128)

    def __str__(self):
        return self.Name

class State(models.Model):
    Name = models.CharField(max_length=128)
    Country = models.ForeignKey(Country, on_delete=models.CASCADE)

    def __str__(self):
        return self.Name

class City(models.Model):
    Name = models.CharField(max_length=128)
    State = models.ForeignKey(State, on_delete=models.CASCADE)

    def __str__(self):
        return self.Name

class RawData(models.Model):
    UtilityFileUpload = models.ForeignKey(UtilityFileUpload, on_delete=models.SET_NULL, null=True)
    RawDataSource = models.ForeignKey(RawDataSource, on_delete=models.SET_NULL, null=True)
    RowDataSourceDetails = models.CharField(max_length=512, blank=True, null=True)
    CompanyName = models.CharField(max_length=255, blank=True, null=True)
    CompanyWebsite = models.URLField(blank=True, null=True)
    CompanyAddress = models.TextField(blank=True, null=True)
    CompanyCity = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True, related_name='CompanyCity')
    CompanyState = models.ForeignKey(State, on_delete=models.SET_NULL, null=True, blank=True, related_name='CompanyState')
    CompanyCountry = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name='CompanyCountry')
    CompanyPinZip = models.CharField(max_length=20, blank=True, null=True)
    CompanySegment = models.ManyToManyField(Segment, blank=True)
    CompanySubsegment = models.ManyToManyField(Subsegment, blank=True)

    PersonName = models.CharField(max_length=255, blank=True, null=True)
    PersonDesignation = models.ForeignKey(Designation, on_delete=models.SET_NULL, null=True, blank=True)
    PersonContact1 = models.CharField(max_length=20, blank=True, null=True, validators=[phone_regex])
    PersonContact2 = models.CharField(max_length=20, blank=True, null=True)
    PersonEmailID1 = models.EmailField(blank=True, null=True)
    PersonEmailID2 = models.EmailField(blank=True, null=True)
    PersonAddress = models.TextField(blank=True, null=True)
    PersonCity = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, blank=True, related_name='PersonCity')
    PersonState = models.ForeignKey(State, on_delete=models.SET_NULL, null=True, blank=True, related_name='PersonState')
    PersonCountry = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name='PersonCountry')
    PersonPinZip = models.CharField(max_length=20, blank=True, null=True)

    IsSegmentMapped = models.BooleanField(default=False)
    IsDesignationMapped = models.BooleanField(default=False)
    IsSpamedData = models.BooleanField(default=False)
    is_processed = models.BooleanField(default=False)  # New field
    alpha_data_records = models.ManyToManyField(
        'core.AlphaData',
        through='RawDataAlphaDataLink',
        related_name='raw_data_records'
    )
    # LastModifiedBy = models.ForeignKey(UserMaster, on_delete=models.SET_NULL, null=True, blank=True, related_name='ModifiedByUserMaster')
    LastModifiedBy = models.ForeignKey('core.UserMaster', on_delete=models.SET_NULL, null=True, blank=True, related_name='ModifiedByUserMaster')
    LastModifiedTS = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.CompanyName or 'Unnamed'} - {self.PersonName or 'No Contact'}"

    
    
class RawDataAlphaDataLink(models.Model):
    raw_data = models.ForeignKey(RawData, on_delete=models.CASCADE)
    alpha_data = models.ForeignKey('core.AlphaData', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
        
    class Meta:
        unique_together = ('raw_data', 'alpha_data')
        verbose_name = 'Raw Data to Alpha Data Link'
        verbose_name_plural = 'Raw Data to Alpha Data Links'

    def __str__(self):
        return f"{self.raw_data} -> {self.alpha_data}"

# Connect the signal
@receiver(post_save, sender=RawData)
def create_alpha_from_raw(sender, instance, created, **kwargs):
    if created and not instance.is_processed:
        from core.models import AlphaData, PersonProfile, CompanyProfile
        
        # Create or get PersonProfile
        person_profile, _ = PersonProfile.objects.get_or_create(
            PersonName=instance.PersonName,
            defaults={
                'Designation': instance.PersonDesignation.Title if instance.PersonDesignation else None,
                'City': instance.PersonCity.Name if instance.PersonCity else None,
                'State': instance.PersonState.Name if instance.PersonState else None,
                'Country': instance.PersonCountry.Name if instance.PersonCountry else None,
                'EmailId1': instance.PersonEmailID1,
                'EmailId2': instance.PersonEmailID2,
                'ContactNo1': instance.PersonContact1,
                'ContactNo2': instance.PersonContact2,
                'CreatedBy': instance.LastModifiedBy,
                'ModifiedBy': instance.LastModifiedBy,
            }
        )
        
        # Create or get CompanyProfile
        company_profile, _ = CompanyProfile.objects.get_or_create(
            CompanyName=instance.CompanyName,
            defaults={
                'City': instance.CompanyCity.Name if instance.CompanyCity else None,
                'State': instance.CompanyState.Name if instance.CompanyState else None,
                'Country': instance.CompanyCountry.Name if instance.CompanyCountry else None,
                'CompanyWebsite': instance.CompanyWebsite,
                'EmailId1': instance.PersonEmailID1,
                'EmailId2': instance.PersonEmailID2,
                'ContactNo1': instance.PersonContact1,
                'ContactNo2': instance.PersonContact2,
                'CreatedBy': instance.LastModifiedBy,
                'ModifiedBy': instance.LastModifiedBy,
            }
        )
        
        # Create initial AlphaData
        alpha_data = AlphaData.objects.create(
            primary_raw_data=instance,
            SourcePerson=person_profile,
            SourceCompany=company_profile,
            CompanyName=instance.CompanyName,
            CompanyWebsite=instance.CompanyWebsite,
            PersonName=instance.PersonName,
            PersonContactNumber1=instance.PersonContact1,
            PersonContactNumber2=instance.PersonContact2,
            PersonEmailId=instance.PersonEmailID1,
            PersonEmailId2=instance.PersonEmailID2,
            PersonCity=instance.PersonCity.Name if instance.PersonCity else None,
            State=instance.PersonState.Name if instance.PersonState else None,
            Country=instance.PersonCountry.Name if instance.PersonCountry else None,
            Desingnation=instance.PersonDesignation.Title if instance.PersonDesignation else None,
            CreatedBy=instance.LastModifiedBy,
            InsertedBy=instance.LastModifiedBy,
            IsActive=True
        )
        
        # Link them through the M2M relationship
        instance.alpha_data_records.add(alpha_data)
        instance.is_processed = True
        instance.save()