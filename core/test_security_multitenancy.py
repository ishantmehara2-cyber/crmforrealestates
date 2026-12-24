from django.test import TestCase, RequestFactory
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.utils import timezone
from core.models import Company, UserMaster, RoleMaster, Property, AlphaData, DirectEnquiry
from rental.models import RentalRenewal
from dashboard.models import DashboardStats
from core.tenant_utils import get_tenant_queryset, verify_tenant_ownership
from core.middleware import TenantMiddleware


class MultiTenancySecurityTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Tenants
        self.tenant_a = Company.objects.create(id=1, CompanyName="Tenant A", subdomain="tenant-a", IsActive=True)
        self.tenant_b = Company.objects.create(id=2, CompanyName="Tenant B", subdomain="tenant-b", IsActive=True)
        self.inactive_tenant = Company.objects.create(id=3, CompanyName="Inactive", subdomain="inactive", IsActive=False)

        # Role & Users
        self.role = RoleMaster.objects.create(RoleTitle="Sales", CreatedBy=1, ModifiedBy=1)
        self.user_a = UserMaster.objects.create(
            id=10, UserName="User A", Email="usera@tenant.com", PrimaryContact=123,
            Designation="Sales", UserRole=self.role, company=self.tenant_a, CreatedBy=1, ModifiedBy=1
        )
        self.super_admin = UserMaster.objects.create(
            id=2, UserName="SuperAdmin", Email="super@tenant.com", PrimaryContact=456,
            Designation="Dev", UserRole=RoleMaster.objects.create(RoleTitle="Super Admin", CreatedBy=1, ModifiedBy=1),
            company=None, CreatedBy=1, ModifiedBy=1
        )

        # Tenant A Records
        self.prop_a = Property.objects.create(property_code="P-A1", property_name="Prop A", company=self.tenant_a)
        self.lead_a = AlphaData.objects.create(customer_name="Lead A", company=self.tenant_a, CreatedBy=self.user_a)
        self.enq_a = DirectEnquiry.objects.create(customer_name="Enq A", customer_mobile="1111111111", company=self.tenant_a, CreatedBy=self.user_a)
        self.rental_a = RentalRenewal.objects.create(
            tenant_name="Tenant A Ren", tenant_mobile="123", owner_name="Owner", owner_mobile="456",
            start_date=timezone.now().date(), total_months=11, company=self.tenant_a
        )
        self.stats_a = DashboardStats.objects.create(
            company=self.tenant_a, date=timezone.now().date(), total_sale_persons=1,
            total_campaigns=1, total_topics=1, total_leads=1, total_lead_value=100, total_lead_proposals=1
        )

        # Tenant B Records
        self.prop_b = Property.objects.create(property_code="P-B1", property_name="Prop B", company=self.tenant_b)
        self.lead_b = AlphaData.objects.create(customer_name="Lead B", company=self.tenant_b, CreatedBy=self.user_a)
        self.enq_b = DirectEnquiry.objects.create(customer_name="Enq B", customer_mobile="2222222222", company=self.tenant_b, CreatedBy=self.user_a)
        self.rental_b = RentalRenewal.objects.create(
            tenant_name="Tenant B Ren", tenant_mobile="123", owner_name="Owner", owner_mobile="456",
            start_date=timezone.now().date(), total_months=11, company=self.tenant_b
        )
        self.stats_b = DashboardStats.objects.create(
            company=self.tenant_b, date=timezone.now().date(), total_sale_persons=1,
            total_campaigns=1, total_topics=1, total_leads=1, total_lead_value=100, total_lead_proposals=1
        )

    def test_1_tenant_a_cannot_view_tenant_b_properties(self):
        """Test that Tenant A queryset excludes Tenant B properties."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(Property.objects.all(), request)
        self.assertIn(self.prop_a, qs)
        self.assertNotIn(self.prop_b, qs)

    def test_2_tenant_a_ownership_verification_blocks_tenant_b(self):
        """Test verify_tenant_ownership raises Http404 when Tenant A tries accessing Tenant B property."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        with self.assertRaises(Http404):
            verify_tenant_ownership(self.prop_b, request)

    def test_3_tenant_a_cannot_view_tenant_b_leads(self):
        """Test that Tenant A queryset excludes Tenant B leads."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(AlphaData.objects.all(), request)
        self.assertIn(self.lead_a, qs)
        self.assertNotIn(self.lead_b, qs)

    def test_4_tenant_a_cannot_access_tenant_b_enquiries(self):
        """Test that Tenant A queryset excludes Tenant B enquiries."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(DirectEnquiry.objects.all(), request)
        self.assertIn(self.enq_a, qs)
        self.assertNotIn(self.enq_b, qs)

    def test_5_tenant_a_cannot_access_tenant_b_rentals(self):
        """Test that Tenant A queryset excludes Tenant B rentals."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(RentalRenewal.objects.all(), request)
        self.assertIn(self.rental_a, qs)
        self.assertNotIn(self.rental_b, qs)

    def test_6_tenant_a_cannot_access_tenant_b_dashboard_stats(self):
        """Test that Tenant A queryset excludes Tenant B dashboard stats."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(DashboardStats.objects.all(), request)
        self.assertIn(self.stats_a, qs)
        self.assertNotIn(self.stats_b, qs)

    def test_7_super_admin_retains_global_access(self):
        """Test that Super Admin can access all tenant records."""
        request = self.factory.get('/')
        request.user = type('AnonymousUser', (), {'is_authenticated': True, 'is_superuser': True})()
        request.tenant = None  # Global mode

        qs = get_tenant_queryset(Property.objects.all(), request)
        self.assertIn(self.prop_a, qs)
        self.assertIn(self.prop_b, qs)

    def test_8_unknown_or_inactive_tenant_domain_rejected(self):
        """Test middleware handling of inactive or unknown tenant domains."""
        request = self.factory.get('/', HTTP_HOST='inactive.localhost:8000')
        request.session = {}

        middleware = TenantMiddleware(lambda r: None)
        middleware(request)

        self.assertIsNone(request.tenant)
        self.assertTrue(request.invalid_tenant_domain)
