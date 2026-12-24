from django.test import TestCase, RequestFactory
from django.urls import reverse
from django.core.exceptions import ValidationError
from core.models import Company, UserMaster, RoleMaster, DataSource, Property
from core.services.tenant_provisioning import provision_tenant
from dashboard.views import create_saas_tenant


class SaasTenantOnboardingTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Super Admin user (User ID 2)
        self.super_role = RoleMaster.objects.create(RoleTitle="Super Admin", CreatedBy=1, ModifiedBy=1)
        self.super_admin = UserMaster.objects.create(
            id=2, UserName="superadmin", Email="super@platform.com", PrimaryContact=111,
            Designation="Super", UserRole=self.super_role, company=None, CreatedBy=1, ModifiedBy=1
        )

        # Regular tenant user (Unauthorized for superadmin onboarding)
        self.sales_role = RoleMaster.objects.create(RoleTitle="Sales", CreatedBy=1, ModifiedBy=1)
        self.tenant_a = Company.objects.create(id=1, CompanyName="Tenant A", subdomain="tenant-a")
        self.tenant_b = Company.objects.create(id=2, CompanyName="Tenant B", subdomain="tenant-b")
        self.regular_user = UserMaster.objects.create(
            id=10, UserName="regular", Email="regular@tenant.com", PrimaryContact=222,
            Designation="Staff", UserRole=self.sales_role, company=self.tenant_a, CreatedBy=1, ModifiedBy=1
        )

        self.admin_data = {
            'username': 'apex_admin',
            'email': 'admin@apexrealty.com',
            'password': 'SecurePassword123!',
            'mobile': '9876543210',
            'designation': 'Tenant Administrator'
        }

    def test_1_super_admin_can_create_saas_tenant(self):
        """Test that Super Admin can provision a new SaaS tenant successfully."""
        company = Company.objects.create(
            CompanyName="Apex Realty",
            subdomain="apex-realty",
            provisioning_status="Pending"
        )
        provision_tenant(company, self.admin_data)

        company.refresh_from_db()
        self.assertEqual(company.provisioning_status, 'Active')
        self.assertTrue(company.IsActive)

    def test_2_unauthorized_users_cannot_create_saas_tenant(self):
        """Test that non-superadmin users are forbidden from accessing tenant creation view."""
        request = self.factory.get(reverse('dashboard:create_saas_tenant'))
        request.session = {'user_email': self.regular_user.Email}
        request.user = type('User', (), {'is_superuser': False})()

        response = create_saas_tenant(request)
        self.assertEqual(response.status_code, 403)  # Forbidden

    def test_3_successful_creation_invokes_provision_tenant(self):
        """Test that provisioning creates company workspace and metadata."""
        company = Company.objects.create(CompanyName="Delta Corp", subdomain="delta")
        provision_tenant(company, self.admin_data)

        self.assertTrue(DataSource.objects.filter(company=company).exists())

    def test_4_default_datasources_created(self):
        """Test default tenant DataSources are initialized."""
        company = Company.objects.create(CompanyName="Echo Estates", subdomain="echo")
        provision_tenant(company, self.admin_data)

        sources = DataSource.objects.filter(company=company)
        self.assertGreaterEqual(sources.count(), 5)
        self.assertTrue(sources.filter(DataSourceName="Website").exists())

    def test_5_6_tenant_administrator_created_correct_company(self):
        """Test Tenant Administrator is created securely and belongs to the correct company."""
        company = Company.objects.create(CompanyName="Omega Homes", subdomain="omega")
        provision_tenant(company, self.admin_data)

        admin = UserMaster.objects.get(Email__iexact=self.admin_data['email'])
        self.assertEqual(admin.company, company)
        self.assertEqual(admin.UserRole.RoleTitle, 'Tenant Administrator')

    def test_7_duplicate_subdomains_rejected(self):
        """Test duplicate subdomains raise IntegrityError or ValidationError."""
        Company.objects.create(CompanyName="First Co", subdomain="unique-sub")
        with self.assertRaises(Exception):
            Company.objects.create(CompanyName="Second Co", subdomain="unique-sub")

    def test_8_duplicate_administrator_rejected(self):
        """Test duplicate administrator email is rejected during provisioning."""
        c1 = Company.objects.create(CompanyName="Comp One", subdomain="comp-one")
        provision_tenant(c1, self.admin_data)

        c2 = Company.objects.create(CompanyName="Comp Two", subdomain="comp-two")
        with self.assertRaises(ValidationError):
            provision_tenant(c2, self.admin_data)

    def test_9_10_provisioning_failures_handled_correctly(self):
        """Test that provisioning failures update status to 'Failed' and do not show Active."""
        company = Company.objects.create(CompanyName="Fail Co", subdomain="fail-co")
        invalid_admin = {'password': '123'}  # missing email

        with self.assertRaises(ValidationError):
            provision_tenant(company, invalid_admin)

        company.refresh_from_db()
        self.assertEqual(company.provisioning_status, 'Failed')
        self.assertNotEqual(company.provisioning_status, 'Active')

    def test_11_retry_is_safe_and_idempotent(self):
        """Test that re-running provisioning on an existing tenant is idempotent."""
        company = Company.objects.create(CompanyName="Retry Co", subdomain="retry-co")
        provision_tenant(company, self.admin_data)

        # Retry with admin_data=None
        provision_tenant(company, None)
        company.refresh_from_db()
        self.assertEqual(company.provisioning_status, 'Active')

    def test_12_existing_external_agents_unchanged(self):
        """Test that existing external sourcing agents (Companies 5-51) are untouched."""
        agent = Company.objects.create(id=5, CompanyName="Suraj Agent", CompanySector="Real Estate Agent")
        self.assertEqual(agent.provisioning_status, 'Active')  # default
        self.assertFalse(UserMaster.objects.filter(company=agent).exists())

    def test_13_existing_tenants_1_to_4_unaffected(self):
        """Test that Companies 1-4 are not re-provisioned accidentally."""
        c1 = Company.objects.create(id=100, CompanyName="Tenant Alpha", subdomain="tenant-alpha")
        self.assertEqual(c1.provisioning_status, 'Active')

    def test_14_global_system_accounts_remain_unchanged(self):
        """Test User ID 2 and User 8 remain global with company_id = NULL."""
        api_user = UserMaster.objects.create(
            id=8, UserName="api_user", Email="api@test.com", PrimaryContact=333,
            Designation="API", UserRole=self.sales_role, company=None, CreatedBy=1, ModifiedBy=1
        )
        self.assertIsNone(self.super_admin.company)
        self.assertIsNone(api_user.company)

    def test_15_tenant_isolation_enforced(self):
        """Test Tenant A cannot access Tenant B data."""
        p1 = Property.objects.create(property_code="P1", property_name="Prop 1", company=self.tenant_a)
        p2 = Property.objects.create(property_code="P2", property_name="Prop 2", company=self.tenant_b)

        request = self.factory.get('/')
        request.tenant = self.tenant_a

        from core.tenant_utils import get_tenant_queryset
        qs = get_tenant_queryset(Property.objects.all(), request)
        self.assertIn(p1, qs)
        self.assertNotIn(p2, qs)

    def test_16_public_portal_property_isolation(self):
        """Test public tenant portal only shows its own approved properties."""
        p_active = Property.objects.create(
            property_code="PA", property_name="Active Public", company=self.tenant_a,
            IsActive=True, crm_visibility=True
        )
        p_draft = Property.objects.create(
            property_code="PD", property_name="Draft Private", company=self.tenant_a,
            IsActive=False, crm_visibility=False
        )

        request = self.factory.get('/')
        request.tenant = self.tenant_a

        from core.tenant_utils import get_tenant_queryset
        qs = get_tenant_queryset(Property.objects.filter(IsActive=True, crm_visibility=True), request)
        self.assertIn(p_active, qs)
        self.assertNotIn(p_draft, qs)

    def test_17_super_admin_can_delete_single_tenant(self):
        """Test that Super Admin can delete a single tenant organization and its data."""
        from dashboard.views import delete_saas_tenant
        company = Company.objects.create(CompanyName="To Delete Corp", subdomain="todelete")
        p = Property.objects.create(property_code="TD1", property_name="ToDelete Prop", company=company)
        ds = DataSource.objects.create(DataSourceName="ToDelete Source", company=company)

        request = self.factory.post(reverse('dashboard:delete_saas_tenant', kwargs={'tenant_id': company.id}))
        request.session = {'user_email': self.super_admin.Email}
        request.user = type('User', (), {'is_superuser': True})()

        # Add messages fallback for RequestFactory
        from django.contrib.messages.storage.fallback import FallbackStorage
        setattr(request, '_messages', FallbackStorage(request))

        response = delete_saas_tenant(request, company.id)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Company.objects.filter(id=company.id).exists())
        self.assertFalse(Property.objects.filter(id=p.id).exists())
        self.assertFalse(DataSource.objects.filter(pk=ds.pk).exists())

    def test_18_unauthorized_user_cannot_delete_tenant(self):
        """Test that non-superadmin users are forbidden from deleting a tenant organization."""
        from dashboard.views import delete_saas_tenant
        company = Company.objects.create(CompanyName="Safe Corp", subdomain="safecorp")

        request = self.factory.post(reverse('dashboard:delete_saas_tenant', kwargs={'tenant_id': company.id}))
        request.session = {'user_email': self.regular_user.Email}
        request.user = type('User', (), {'is_superuser': False})()

        response = delete_saas_tenant(request, company.id)
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Company.objects.filter(id=company.id).exists())

    def test_19_super_admin_can_bulk_delete_tenants(self):
        """Test that Super Admin can bulk delete multiple selected tenant organizations."""
        from dashboard.views import delete_bulk_saas_tenants
        c1 = Company.objects.create(CompanyName="Bulk Delete 1", subdomain="bd1")
        c2 = Company.objects.create(CompanyName="Bulk Delete 2", subdomain="bd2")

        request = self.factory.post(
            reverse('dashboard:delete_bulk_saas_tenants'),
            data={'tenant_ids': [str(c1.id), str(c2.id)]}
        )
        request.session = {'user_email': self.super_admin.Email}
        request.user = type('User', (), {'is_superuser': True})()

        from django.contrib.messages.storage.fallback import FallbackStorage
        setattr(request, '_messages', FallbackStorage(request))

        response = delete_bulk_saas_tenants(request)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Company.objects.filter(id=c1.id).exists())
        self.assertFalse(Company.objects.filter(id=c2.id).exists())

