import logging
from django.db import transaction
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import make_password
from core.models import Company, UserMaster, RoleMaster, DataSource

logger = logging.getLogger(__name__)


def provision_tenant(company, admin_data=None):
    """
    Idempotently provisions a new tenant organization workspace:
    1. Sets company provisioning_status to 'Provisioning'.
    2. Initializes default tenant DataSources (Website, 99Acres, NoBroker, MagicBricks, etc.).
    3. Creates initial tenant administrator UserMaster if admin_data provided.
    4. Sets company provisioning_status to 'Active'.

    Raises ValidationError if validation fails.
    """
    if not company:
        raise ValidationError("Company instance required for provisioning.")

    logger.info(f"Starting provisioning for Company ID {company.id} ({company.CompanyName})")

    try:
        with transaction.atomic():
            company.provisioning_status = 'Provisioning'
            company.IsActive = True
            company.save(update_fields=['provisioning_status', 'IsActive', 'ModifiedTs'])

            # 1. Initialize default tenant DataSources
            default_sources = [
                'Website', '99Acres', 'NoBroker', 'MagicBricks',
                'Email', 'Phone', 'Walk-in', 'Facebook', 'Referral'
            ]
            for source_name in default_sources:
                DataSource.objects.get_or_create(
                    DataSourceName=source_name,
                    company=company,
                    defaults={'IsActive': True, 'Remark': f'Default system source for {company.CompanyName}'}
                )

            # 2. Create Initial Tenant Administrator if admin_data is provided
            if admin_data:
                email = admin_data.get('email')
                if not email:
                    raise ValidationError("Tenant administrator email is required.")

                if UserMaster.objects.filter(Email__iexact=email).exists():
                    raise ValidationError(f"User with email {email} already exists.")

                # Get or create Tenant Admin role
                admin_role, _ = RoleMaster.objects.get_or_create(
                    RoleTitle='Tenant Administrator',
                    defaults={
                        'RoleDescription': 'Full tenant administration privileges',
                        'CanAccessCore': True,
                        'CanAccessMaster': True,
                        'CanAccessRoleModule': True,
                        'CanAccessUserModule': True,
                        'CanAccessAssignment': True,
                        'CanAccessMonitor': True,
                        'CanAccessSalesExecutive': True,
                        'CreatedBy': 1,
                        'ModifiedBy': 1
                    }
                )

                raw_password = admin_data.get('password')
                if not raw_password:
                    raise ValidationError("Tenant administrator password is required.")

                # Hash password securely (SHA256 hex or Django make_password format)
                import hashlib
                hashed_pwd = hashlib.sha256(raw_password.encode('utf-8')).hexdigest()

                raw_mobile = admin_data.get('mobile')
                try:
                    contact_val = int(raw_mobile) if raw_mobile and str(raw_mobile).strip() else 9999999999
                except (ValueError, TypeError):
                    contact_val = 9999999999

                UserMaster.objects.create(
                    UserName=admin_data.get('username') or email.split('@')[0],
                    Email=email,
                    Password=hashed_pwd,
                    PrimaryContact=contact_val,
                    Designation=admin_data.get('designation', 'Tenant Administrator'),
                    UserRole=admin_role,
                    company=company,
                    IsActive=True,
                    IsResetRequired=False,
                    CreatedBy=1,
                    ModifiedBy=1
                )
                logger.info(f"Created tenant administrator {email} for Company {company.CompanyName}")

            # Set status to Active upon successful completion
            company.provisioning_status = 'Active'
            company.save(update_fields=['provisioning_status', 'ModifiedTs'])
            logger.info(f"Provisioning successfully completed for Company ID {company.id}")

            return company

    except Exception as e:
        logger.error(f"Provisioning failed for Company ID {company.id}: {str(e)}")
        company.provisioning_status = 'Failed'
        company.save(update_fields=['provisioning_status', 'ModifiedTs'])
        if isinstance(e, ValidationError):
            raise e
        raise ValidationError(f"Tenant provisioning failed: {str(e)}")
