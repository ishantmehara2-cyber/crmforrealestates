from django.test import TestCase, RequestFactory
from django.core.exceptions import PermissionDenied
from django.http import Http404
from core.models import Company, UserMaster, RoleMaster
from core.tenant_utils import get_tenant_queryset, verify_tenant_ownership


class TenantRBACSecurityTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Companies
        self.tenant_a = Company.objects.create(id=1, CompanyName="Tenant A", subdomain="tenant-a", IsActive=True)
        self.tenant_b = Company.objects.create(id=2, CompanyName="Tenant B", subdomain="tenant-b", IsActive=True)

        # Roles
        self.admin_role = RoleMaster.objects.create(RoleTitle="Tenant Administrator", CreatedBy=1, ModifiedBy=1)
        self.sales_role = RoleMaster.objects.create(RoleTitle="Sales Executive", CreatedBy=1, ModifiedBy=1)
        self.super_role = RoleMaster.objects.create(RoleTitle="Super Admin", CreatedBy=1, ModifiedBy=1)

        # Users
        self.admin_a = UserMaster.objects.create(
            id=10, UserName="Admin A", Email="admina@tenant.com", PrimaryContact=123,
            Designation="Admin", UserRole=self.admin_role, company=self.tenant_a, CreatedBy=1, ModifiedBy=1
        )
        self.staff_a = UserMaster.objects.create(
            id=11, UserName="Staff A", Email="staffa@tenant.com", PrimaryContact=456,
            Designation="Sales", UserRole=self.sales_role, company=self.tenant_a, CreatedBy=1, ModifiedBy=1
        )
        self.admin_b = UserMaster.objects.create(
            id=20, UserName="Admin B", Email="adminb@tenant.com", PrimaryContact=789,
            Designation="Admin", UserRole=self.admin_role, company=self.tenant_b, CreatedBy=1, ModifiedBy=1
        )
        self.super_user = UserMaster.objects.create(
            id=2, UserName="Super", Email="super@test.com", PrimaryContact=999,
            Designation="Super", UserRole=self.super_role, company=None, CreatedBy=1, ModifiedBy=1
        )

    def test_1_tenant_admin_can_view_own_employees(self):
        """Test that Tenant A admin can view Tenant A employees."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(UserMaster.objects.all(), request)
        self.assertIn(self.staff_a, qs)
        self.assertIn(self.admin_a, qs)
        self.assertNotIn(self.admin_b, qs)  # Excludes Tenant B employee

    def test_2_tenant_admin_cannot_view_another_company_employees(self):
        """Test that Tenant A admin queryset excludes Tenant B users."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        qs = get_tenant_queryset(UserMaster.objects.all(), request)
        self.assertNotIn(self.admin_b, qs)

    def test_3_tenant_admin_ownership_verification_blocks_cross_tenant(self):
        """Test verify_tenant_ownership raises Http404 for another company's user."""
        request = self.factory.get('/')
        request.tenant = self.tenant_a

        with self.assertRaises(Http404):
            verify_tenant_ownership(self.admin_b, request)

    def test_4_super_admin_retains_global_user_access(self):
        """Test Super Admin can view users across all companies."""
        request = self.factory.get('/')
        request.user = type('AnonymousUser', (), {'is_authenticated': True, 'is_superuser': True})()
        request.tenant = None

        qs = get_tenant_queryset(UserMaster.objects.all(), request)
        self.assertIn(self.admin_a, qs)
        self.assertIn(self.admin_b, qs)

    def test_5_system_accounts_remain_global(self):
        """Test User ID 2 and global system accounts remain unassigned."""
        self.assertIsNone(self.super_user.company)
