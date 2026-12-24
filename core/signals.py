# core/signals.py

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Assignment, AssignmentHistory,StatusMaster
from django.db.models.signals import post_migrate
# signals.py - Quick fix
@receiver(post_save, sender=Assignment)
def record_assignment_history(sender, instance, created, **kwargs):
    """
    Create history when assignment is created or updated
    """
    try:
        alpha = instance.alpha_data
        
        if created:
            # New assignment created
            customer_name = alpha.customer_name if alpha and alpha.customer_name else "Customer"
            history_text = f"Assigned to {instance.assign_to.UserName} by {instance.assign_by.UserName} for {customer_name}"
        else:
            # Assignment updated
            customer_name = alpha.customer_name if alpha and alpha.customer_name else "Customer"
            history_text = f"Assignment updated by {instance.assign_by.UserName if instance.assign_by else 'System'} for {customer_name}"
        
        # Add remark if exists
        if instance.remark:
            history_text += f" - {instance.remark}"
        
        # Create history record
        AssignmentHistory.objects.create(
            Assignment=instance,
            History=history_text,
            created_at=timezone.now()
        )
        
    except Exception as e:
        print(f"Error creating assignment history: {e}")
        # Don't crash the app if history fails
        pass

# signals.py मध्ये
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from .models import StatusMaster

@receiver(post_migrate)
def create_status_master(sender, **kwargs):
    if sender.name == 'core':
        from .models import UserMaster
        statuses = [
            'Not Contacted',
            'Contacted',
            'Interested',
            'Not Interested',
            'Confirm',
            'Follow Up',
            'Closed'
        ]

        admin_user = UserMaster.objects.first()
        admin_id = admin_user.id if admin_user else None

        for status in statuses:
            obj, created = StatusMaster.objects.get_or_create(
                Status=status,
                defaults={
                    'IsActive': True,
                    'CreatedBy_id': admin_id,
                    'ModifiedBy_id': admin_id
                }
            )
            if created:
                print(f"Created status: {status}")


from django.db.models.signals import post_delete
from .models import Property
from .services.homefirst_sync import delete_property_from_thf

@receiver(post_delete, sender=Property)
def sync_property_deletion_to_thf(sender, instance, **kwargs):
    """
    Triggers automatic property deletion sync to THF whenever a Property is deleted in CRM.
    """
    try:
        external_id = instance.property_code or f"PROP-{instance.id:04d}"
        delete_property_from_thf(external_id)
    except Exception as e:
        print(f"Error dispatching property deletion to THF: {e}")