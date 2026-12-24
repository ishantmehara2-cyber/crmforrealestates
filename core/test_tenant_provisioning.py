from django.test import TestCase
from django.core.exceptions import ValidationError
from core.models import Company, UserMaster, RoleMaster, DataSource
from core.services.tenant_provisioning import provision_tenant


class TenantProvisioningTestCase(TestCase):

    def setUp(self):
        self.admin_data = {
            'username': 'admin_alpha',
            'email': 'admin@alpharealty.com',
            'password': 'SecurePassword123!',
            'mobile': 9876543210,
            'designation': 'Managing Director'
        }

    def test_1_new_tenant_creation_and_provisioning(self):
        """Test successful automatic tenant provisioning including DataSources and Admin user."""
        company = Company.objects.create(
            CompanyName="Alpha Realty",
            CompanyEmail="contact@alpharealty.com",
            CompanyContactNo="9876543210"
        )

        self.assertEqual(company.subdomain, "alpha-realty")

        # Provision tenant
        provisioned = provision_tenant(company, self.admin_data)

        self.assertEqual(provisioned.provisioning_status, 'Active')
        self.assertTrue(provisioned.IsActive)

        # Verify default DataSources created
        sources = DataSource.objects.filter(company=company)
        self.assertGreaterEqual(sources.count(), 5)

        # Verify tenant administrator created
        admin_user = UserMaster.objects.get(Email__iexact='admin@alpharealty.com')
        self.assertEqual(admin_user.company, company)
        self.assertEqual(admin_user.UserRole.RoleTitle, 'Tenant Administrator')

    def test_2_duplicate_subdomain_rejection(self):
        """Test that duplicate subdomains raise IntegrityError or ValidationError."""
        Company.objects.create(CompanyName="Beta Corp", subdomain="beta-corp")

        with self.assertRaises(Exception):
            Company.objects.create(CompanyName="Beta Corp 2", subdomain="beta-corp")

    def test_3_duplicate_admin_email_rejection(self):
        """Test that provisioning with an already registered admin email fails safely."""
        company1 = Company.objects.create(CompanyName="Company One")
        provision_tenant(company1, self.admin_data)

        company2 = Company.objects.create(CompanyName="Company Two")
        with self.assertRaises(ValidationError):
            provision_tenant(company2, self.admin_data)

    def test_4_failed_provisioning_status_tracking(self):
        """Test that provisioning failures update status to 'Failed'."""
        company = Company.objects.create(CompanyName="Failing Company")

        # Invalid admin data lacking email
        invalid_admin_data = {'password': '123'}

        with self.assertRaises(ValidationError):
            provision_tenant(company, invalid_admin_data)

        company.refresh_from_db()
        self.assertEqual(company.provisioning_status, 'Failed')

    def test_5_idempotent_provisioning(self):
        """Test that running provision_tenant multiple times is safe and idempotent."""
        company = Company.objects.create(CompanyName="Gamma Homes")
        provision_tenant(company, self.admin_data)

        # Run second time without error
        provision_tenant(company, None)
        company.refresh_from_db()
        self.assertEqual(company.provisioning_status, 'Active')

    def test_6_existing_tenants_remain_unaffected(self):
        """Test that provisioning a new tenant does not affect existing companies."""
        c1 = Company.objects.create(CompanyName="Existing Tenant")
        c2 = Company.objects.create(CompanyName="New Tenant")

        provision_tenant(c2, self.admin_data)

        c1.refresh_from_db()
        self.assertEqual(c1.provisioning_status, 'Active')
        self.assertFalse(UserMaster.objects.filter(company=c1).exists())
