from datetime import date, timedelta
from django.test import TestCase, RequestFactory
from core.models import Company, UserMaster, RoleMaster, Property, AlphaData
from rental.models import RentalRenewal
from core.middleware import TenantMiddleware
from core.tenant_utils import get_tenant_queryset


class OrganizationPropertyAndTenantIsolationTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Create 2 distinct client organizations (Tenants)
        self.company_a = Company.objects.create(
            id=10, CompanyName="Alpha Developers", subdomain="alphadev",
            provisioning_status="Active", IsActive=True
        )
        self.company_b = Company.objects.create(
            id=20, CompanyName="Beta Real Estate", subdomain="betareal",
            provisioning_status="Active", IsActive=True
        )

        # Create Roles
        self.role_super = RoleMaster.objects.create(RoleTitle="Super Admin", CreatedBy=1, ModifiedBy=1)
        self.role_admin = RoleMaster.objects.create(RoleTitle="Tenant Admin", CreatedBy=1, ModifiedBy=1)

        # Users
        self.superadmin = UserMaster.objects.create(
            id=2, UserName="Super Admin", Email="superadmin@platform.com", PrimaryContact=9876543210,
            UserRole=self.role_super, company=None, IsActive=True, CreatedBy=1, ModifiedBy=1
        )
        self.user_company_a = UserMaster.objects.create(
            id=101, UserName="Alpha Manager", Email="admin@alphadev.com", PrimaryContact=9876543211,
            UserRole=self.role_admin, company=self.company_a, IsActive=True, CreatedBy=1, ModifiedBy=1
        )
        self.user_company_b = UserMaster.objects.create(
            id=201, UserName="Beta Manager", Email="admin@betareal.com", PrimaryContact=9876543212,
            UserRole=self.role_admin, company=self.company_b, IsActive=True, CreatedBy=1, ModifiedBy=1
        )

        # Properties
        self.prop_a = Property.objects.create(
            property_code="PROP-ALPHA-1", property_name="Alpha Residency",
            company=self.company_a, IsActive=True, website_slug="alpha-residency"
        )
        self.prop_b = Property.objects.create(
            property_code="PROP-BETA-1", property_name="Beta Towers",
            company=self.company_b, IsActive=True, website_slug="beta-towers"
        )

        # Leads (AlphaData)
        self.lead_a = AlphaData.objects.create(
            customer_name="Alpha Client", customer_email="client@alpha.com",
            company=self.company_a, InsertedBy=self.user_company_a, IsActive=True
        )
        self.lead_b = AlphaData.objects.create(
            customer_name="Beta Client", customer_email="client@beta.com",
            company=self.company_b, InsertedBy=self.user_company_b, IsActive=True
        )

        # Rentals
        today = date.today()
        self.rental_a = RentalRenewal.objects.create(
            tenant_name="Tenant Alpha", property=self.prop_a,
            start_date=today, end_date=today + timedelta(days=365), total_months=12,
            company=self.company_a, agent=self.company_a
        )
        self.rental_b = RentalRenewal.objects.create(
            tenant_name="Tenant Beta", property=self.prop_b,
            start_date=today, end_date=today + timedelta(days=365), total_months=12,
            company=self.company_b, agent=self.company_b
        )

    def test_1_property_isolation_per_organization(self):
        """Test that Property queryset returns ONLY the organization's own properties."""
        request_a = self.factory.get('/core/property-list/')
        request_a.tenant = self.company_a

        qs_a = get_tenant_queryset(Property.objects.filter(IsActive=True), request_a)

        self.assertIn(self.prop_a, qs_a)
        self.assertNotIn(self.prop_b, qs_a)

        request_b = self.factory.get('/core/property-list/')
        request_b.tenant = self.company_b
        qs_b = get_tenant_queryset(Property.objects.filter(IsActive=True), request_b)

        self.assertIn(self.prop_b, qs_b)
        self.assertNotIn(self.prop_a, qs_b)

    def test_2_public_portal_property_isolation(self):
        """Test that client portal displays only that organization's properties."""
        request = self.factory.get('/portal/')
        request.tenant = self.company_a

        qs = get_tenant_queryset(Property.objects.filter(IsActive=True), request)
        self.assertIn(self.prop_a, qs)
        self.assertNotIn(self.prop_b, qs)

    def test_3_crm_lead_and_user_isolation(self):
        """Test that CRM leads and users are strictly isolated per organization."""
        request_a = self.factory.get('/crm/alphadatalist/')
        request_a.tenant = self.company_a

        leads_a = get_tenant_queryset(AlphaData.objects.filter(IsActive=True), request_a)
        users_a = get_tenant_queryset(UserMaster.objects.filter(IsActive=True), request_a)

        self.assertIn(self.lead_a, leads_a)
        self.assertNotIn(self.lead_b, leads_a)

        self.assertIn(self.user_company_a, users_a)
        self.assertNotIn(self.user_company_b, users_a)

    def test_4_rental_renewals_isolation(self):
        """Test that Rental Renewals are strictly isolated per organization."""
        request_a = self.factory.get('/rentals/')
        request_a.tenant = self.company_a

        rentals_a = get_tenant_queryset(RentalRenewal.objects.all(), request_a)
        self.assertIn(self.rental_a, rentals_a)
        self.assertNotIn(self.rental_b, rentals_a)

    def test_5_organization_switching(self):
        """Test Superadmin organization context switching via middleware."""
        request = self.factory.get('/core/property-list/')
        request.session = {'user_email': self.superadmin.Email, 'active_company_id': self.company_a.id}

        middleware = TenantMiddleware(lambda r: None)
        middleware(request)

        self.assertEqual(request.tenant, self.company_a)

        qs = get_tenant_queryset(Property.objects.filter(IsActive=True), request)
        self.assertIn(self.prop_a, qs)
        self.assertNotIn(self.prop_b, qs)
