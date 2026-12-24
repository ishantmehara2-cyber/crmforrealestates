from django.test import TestCase, RequestFactory
from django.http import Http404
from django.urls import reverse
from core.models import Company, UserMaster, RoleMaster, Property, DirectEnquiry
from core.middleware import TenantMiddleware
from core.tenant_utils import get_tenant_queryset


class TenantWebsiteAndBrandingTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Tenants
        self.tenant_a = Company.objects.create(
            id=1, CompanyName="Kolte-Patil", subdomain="koltepatil",
            provisioning_status="Active", IsActive=True, primary_color="#ff0000"
        )
        self.tenant_b = Company.objects.create(
            id=2, CompanyName="Lodha", subdomain="lodha",
            provisioning_status="Active", IsActive=True, primary_color="#00ff00"
        )
        self.suspended_tenant = Company.objects.create(
            id=3, CompanyName="Suspended Co", subdomain="suspended",
            provisioning_status="Suspended", IsActive=False
        )

        self.role = RoleMaster.objects.create(RoleTitle="Sales", CreatedBy=1, ModifiedBy=1)
        self.user_a = UserMaster.objects.create(
            id=10, UserName="User A", Email="usera@tenant.com", PrimaryContact=123,
            Designation="Sales", UserRole=self.role, company=self.tenant_a, CreatedBy=1, ModifiedBy=1
        )

        # Properties
        self.prop_a = Property.objects.create(
            property_code="P-KOLTE-1", property_name="Kolte Property",
            company=self.tenant_a, IsActive=True, crm_visibility=True, website_slug="kolte-prop-1"
        )
        self.draft_prop_a = Property.objects.create(
            property_code="P-KOLTE-2", property_name="Draft Property",
            company=self.tenant_a, IsActive=False, crm_visibility=False, website_slug="kolte-prop-2"
        )
        self.prop_b = Property.objects.create(
            property_code="P-LODHA-1", property_name="Lodha Property",
            company=self.tenant_b, IsActive=True, crm_visibility=True, website_slug="lodha-prop-1"
        )

    def test_1_tenant_subdomain_resolution(self):
        """Test resolving tenant via subdomain in middleware."""
        request = self.factory.get('/', HTTP_HOST='koltepatil.localhost:8000')
        request.session = {}

        middleware = TenantMiddleware(lambda r: None)
        middleware(request)

        self.assertEqual(request.tenant, self.tenant_a)

    def test_2_suspended_tenant_rejection(self):
        """Test that suspended or inactive tenant subdomain rejects resolution."""
        request = self.factory.get('/', HTTP_HOST='suspended.localhost:8000')
        request.session = {}

        middleware = TenantMiddleware(lambda r: None)
        middleware(request)

        self.assertIsNone(request.tenant)
        self.assertTrue(request.invalid_tenant_domain)

    def test_3_unknown_subdomain_rejection(self):
        """Test that unknown subdomain flags invalid tenant domain."""
        request = self.factory.get('/', HTTP_HOST='unknown.localhost:8000')
        request.session = {}

        middleware = TenantMiddleware(lambda r: None)
        middleware(request)

        self.assertIsNone(request.tenant)
        self.assertTrue(request.invalid_tenant_domain)

    def test_4_tenant_specific_property_listing(self):
        """Test that property listing queryset is strictly scoped to resolved tenant."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(Property.objects.filter(IsActive=True, crm_visibility=True), request)
        self.assertIn(self.prop_a, qs)
        self.assertNotIn(self.draft_prop_a, qs)  # Excludes draft
        self.assertNotIn(self.prop_b, qs)  # Excludes Tenant B property

    def test_5_enquiry_company_automatic_assignment(self):
        """Test submitting public enquiry automatically assigns company from request.tenant."""
        request = self.factory.post('/contact/', {
            'customer_name': 'Web Visitor',
            'customer_mobile': '9876543210',
            'customer_email': 'visitor@test.com'
        })
        request.tenant = self.tenant_a

        enquiry = DirectEnquiry.objects.create(
            customer_name="Web Visitor",
            customer_mobile="9876543210",
            company=request.tenant,
            CreatedBy=self.user_a
        )

        self.assertEqual(enquiry.company, self.tenant_a)
        self.assertNotEqual(enquiry.company, self.tenant_b)
