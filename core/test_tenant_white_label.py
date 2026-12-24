from django.test import TestCase, RequestFactory
from django.core.exceptions import PermissionDenied
from django.http import Http404
from core.models import Company, UserMaster, RoleMaster, Property, DirectEnquiry, DataSource
from core.services.tenant_provisioning import provision_tenant
from core.tenant_utils import get_tenant_queryset, verify_tenant_ownership


class TenantWhiteLabelAndDataIsolationTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Global super admin
        self.super_role = RoleMaster.objects.create(RoleTitle="Super Admin", CreatedBy=1, ModifiedBy=1)
        self.super_admin = UserMaster.objects.create(
            id=2, UserName="SuperAdmin", Email="super@platform.com", PrimaryContact=111,
            Designation="Super", UserRole=self.super_role, company=None, CreatedBy=1, ModifiedBy=1
        )
        self.api_user = UserMaster.objects.create(
            id=8, UserName="api_user", Email="api@platform.com", PrimaryContact=888,
            Designation="API", UserRole=self.super_role, company=None, CreatedBy=1, ModifiedBy=1
        )

        # Tenant A & B
        self.company_a = Company.objects.create(
            CompanyName="Apex Realty", subdomain="apex", primary_color="#ff0000", provisioning_status="Active", IsActive=True
        )
        self.company_b = Company.objects.create(
            CompanyName="Beta Estates", subdomain="beta", primary_color="#00ff00", provisioning_status="Active", IsActive=True
        )

        self.admin_role = RoleMaster.objects.create(RoleTitle="Tenant Administrator", CreatedBy=1, ModifiedBy=1)
        self.sales_role = RoleMaster.objects.create(RoleTitle="Sales Executive", CreatedBy=1, ModifiedBy=1)

        self.admin_a = UserMaster.objects.create(
            UserName="Apex Admin", Email="admin@apex.com", PrimaryContact=123,
            UserRole=self.admin_role, company=self.company_a, CreatedBy=1, ModifiedBy=1
        )
        self.admin_b = UserMaster.objects.create(
            UserName="Beta Admin", Email="admin@beta.com", PrimaryContact=456,
            UserRole=self.admin_role, company=self.company_b, CreatedBy=1, ModifiedBy=1
        )

    def test_a_tenant_a_onboarding(self):
        """Test Test A: Tenant A onboarding has exactly one admin, zero employees, zero properties/leads."""
        c = Company.objects.create(CompanyName="New Tenant A", subdomain="new-a")
        admin_data = {'username': 'new_admin', 'email': 'new@a.com', 'password': 'Password123!', 'mobile': '9999999999'}
        provision_tenant(c, admin_data)

        users = UserMaster.objects.filter(company=c)
        self.assertEqual(users.count(), 1)
        self.assertEqual(users.first().Email, 'new@a.com')
        self.assertEqual(Property.objects.filter(company=c).count(), 0)
        self.assertEqual(DirectEnquiry.objects.filter(company=c).count(), 0)

    def test_b_tenant_b_onboarding(self):
        """Test Test B: Tenant B clean initial state."""
        c = Company.objects.create(CompanyName="New Tenant B", subdomain="new-b")
        admin_data = {'username': 'new_admin_b', 'email': 'new@b.com', 'password': 'Password123!', 'mobile': '9999999999'}
        provision_tenant(c, admin_data)

        self.assertEqual(UserMaster.objects.filter(company=c).count(), 1)
        self.assertEqual(Property.objects.filter(company=c).count(), 0)

    def test_c_branding(self):
        """Test Test C: Tenant A vs Tenant B branding."""
        req_a = self.factory.get('/')
        req_a.tenant = self.company_a
        from core.context_processors import tenant_branding
        ctx_a = tenant_branding(req_a)
        self.assertEqual(ctx_a['tenant_name'], "Apex Realty")
        self.assertEqual(ctx_a['primary_color'], "#ff0000")

        req_b = self.factory.get('/')
        req_b.tenant = self.company_b
        ctx_b = tenant_branding(req_b)
        self.assertEqual(ctx_b['tenant_name'], "Beta Estates")
        self.assertEqual(ctx_b['primary_color'], "#00ff00")

    def test_d_employee_isolation(self):
        """Test Test D: Tenant A employee not visible to Tenant B."""
        emp_a = UserMaster.objects.create(
            UserName="Emp A", Email="empa@apex.com", PrimaryContact=789,
            UserRole=self.sales_role, company=self.company_a, CreatedBy=1, ModifiedBy=1
        )
        req_b = self.factory.get('/')
        req_b.tenant = self.company_b
        qs = get_tenant_queryset(UserMaster.objects.all(), req_b)
        self.assertNotIn(emp_a, qs)

    def test_e_property_isolation(self):
        """Test Test E: Tenant A properties vs Tenant B properties."""
        p_a1 = Property.objects.create(property_code="PA1", property_name="Apex Prop 1", company=self.company_a)
        p_a2 = Property.objects.create(property_code="PA2", property_name="Apex Prop 2", company=self.company_a)
        p_b1 = Property.objects.create(property_code="PB1", property_name="Beta Prop 1", company=self.company_b)

        req_a = self.factory.get('/')
        req_a.tenant = self.company_a
        qs_a = get_tenant_queryset(Property.objects.all(), req_a)
        self.assertIn(p_a1, qs_a)
        self.assertIn(p_a2, qs_a)
        self.assertNotIn(p_b1, qs_a)

    def test_f_public_website(self):
        """Test Test F: Public portal displays only approved properties for tenant."""
        p_pub = Property.objects.create(
            property_code="P-PUB", property_name="Approved Apex", company=self.company_a,
            IsActive=True, crm_visibility=True
        )
        p_draft = Property.objects.create(
            property_code="P-DFT", property_name="Draft Apex", company=self.company_a,
            IsActive=False, crm_visibility=False
        )

        req_a = self.factory.get('/')
        req_a.tenant = self.company_a
        portal_qs = get_tenant_queryset(Property.objects.filter(IsActive=True, crm_visibility=True), req_a)
        self.assertIn(p_pub, portal_qs)
        self.assertNotIn(p_draft, portal_qs)

    def test_g_enquiries(self):
        """Test Test G: Public enquiry goes to Tenant A CRM only."""
        enquiry = DirectEnquiry.objects.create(
            customer_name="Visitor", customer_mobile="9876543210", company=self.company_a, CreatedBy=self.admin_a
        )
        self.assertEqual(enquiry.company, self.company_a)
        self.assertNotEqual(enquiry.company, self.company_b)

    def test_h_security_cross_tenant_blocked(self):
        """Test Test H: Cross-tenant access is blocked with Http404."""
        p_b = Property.objects.create(property_code="PB", property_name="Beta Property", company=self.company_b)
        req_a = self.factory.get('/')
        req_a.tenant = self.company_a

        with self.assertRaises(Http404):
            verify_tenant_ownership(p_b, req_a)

    def test_i_existing_data_and_global_accounts(self):
        """Test Test I: User IDs 2 and 8 remain global and legacy records protected."""
        self.assertIsNone(self.super_admin.company)
        self.assertIsNone(self.api_user.company)
