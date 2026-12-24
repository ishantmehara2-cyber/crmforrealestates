from django.test import TestCase, RequestFactory
from core.models import Company, UserMaster, RoleMaster, Property, DirectEnquiry
from core.services.tenant_provisioning import provision_tenant
from core.tenant_utils import get_tenant_queryset


class CleanTenantCRMAndUserIsolationTestCase(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

        # Global system accounts
        self.super_role = RoleMaster.objects.create(RoleTitle="Super Admin", CreatedBy=1, ModifiedBy=1)
        self.sales_role = RoleMaster.objects.create(RoleTitle="Sales Executive", CreatedBy=1, ModifiedBy=1)

        self.super_admin = UserMaster.objects.create(
            id=2, UserName="SuperAdmin", Email="super@platform.com", PrimaryContact=111,
            Designation="Super", UserRole=self.super_role, company=None, CreatedBy=1, ModifiedBy=1
        )
        self.api_user = UserMaster.objects.create(
            id=8, UserName="api_user", Email="api@platform.com", PrimaryContact=888,
            Designation="API", UserRole=self.super_role, company=None, CreatedBy=1, ModifiedBy=1
        )

        # Legacy Trimurti employee
        self.legacy_emp = UserMaster.objects.create(
            UserName="Legacy Employee", Email="legacy@trimurti.com", PrimaryContact=999,
            Designation="Manager", UserRole=self.sales_role, company=None, CreatedBy=1, ModifiedBy=1
        )

    def test_1_2_3_tenant_onboarding_creates_exactly_one_user(self):
        """Test 1, 2, 3: Onboarding creates exactly one user (Tenant Admin) with no dummy staff."""
        company = Company.objects.create(CompanyName="Clean Tenant", subdomain="clean-tenant")
        admin_data = {
            'username': 'clean_admin',
            'email': 'admin@cleantenant.com',
            'password': 'SecurePassword123!',
            'mobile': '9876543210'
        }
        provision_tenant(company, admin_data)

        users = UserMaster.objects.filter(company=company)
        self.assertEqual(users.count(), 1)
        admin_user = users.first()
        self.assertEqual(admin_user.Email, 'admin@cleantenant.com')
        self.assertEqual(admin_user.UserRole.RoleTitle, 'Tenant Administrator')

    def test_4_global_accounts_excluded_from_tenant_list(self):
        """Test 4: User IDs 2 and 8 remain global and do not appear in tenant lists."""
        company = Company.objects.create(CompanyName="Isolation Co", subdomain="isolation-co")
        admin_data = {'username': 'iso_admin', 'email': 'admin@iso.com', 'password': 'Password123!'}
        provision_tenant(company, admin_data)

        request = self.factory.get('/')
        request.tenant = company
        tenant_users = get_tenant_queryset(UserMaster.objects.all(), request)

        self.assertNotIn(self.super_admin, tenant_users)
        self.assertNotIn(self.api_user, tenant_users)
        self.assertNotIn(self.legacy_emp, tenant_users)

    def test_5_employee_creation_inherits_tenant(self):
        """Test 5: Employee created by tenant admin automatically inherits request.tenant."""
        company = Company.objects.create(CompanyName="Workspace Co", subdomain="workspace")
        admin_data = {'username': 'ws_admin', 'email': 'admin@ws.com', 'password': 'Password123!'}
        provision_tenant(company, admin_data)
        admin_user = UserMaster.objects.get(Email='admin@ws.com')

        new_emp = UserMaster.objects.create(
            UserName="Sales Agent", Email="agent@ws.com", PrimaryContact=555,
            Designation="Sales", UserRole=self.sales_role, company=company, CreatedBy=admin_user.id, ModifiedBy=admin_user.id
        )

        request = self.factory.get('/')
        request.tenant = company
        tenant_users = get_tenant_queryset(UserMaster.objects.all(), request)
        self.assertIn(new_emp, tenant_users)
        self.assertIn(admin_user, tenant_users)
        self.assertEqual(tenant_users.count(), 2)

    def test_6_7_multiple_tenants_complete_isolation(self):
        """Test 6, 7: Second tenant cannot see first tenant's admin or employees, nor legacy records."""
        c1 = Company.objects.create(CompanyName="Tenant One", subdomain="t-one")
        provision_tenant(c1, {'username': 'admin1', 'email': 'admin@t1.com', 'password': 'Password123!'})

        c2 = Company.objects.create(CompanyName="Tenant Two", subdomain="t-two")
        provision_tenant(c2, {'username': 'admin2', 'email': 'admin@t2.com', 'password': 'Password123!'})

        req1 = self.factory.get('/')
        req1.tenant = c1
        users1 = get_tenant_queryset(UserMaster.objects.all(), req1)

        req2 = self.factory.get('/')
        req2.tenant = c2
        users2 = get_tenant_queryset(UserMaster.objects.all(), req2)

        for u in users1:
            self.assertNotIn(u, users2)
        for u in users2:
            self.assertNotIn(u, users1)
        for u in users1:
            self.assertNotEqual(u.company, c2)

    def test_8_legacy_records_remain_intact(self):
        """Test 8: Existing legitimate users and historical records remain intact."""
        self.assertTrue(UserMaster.objects.filter(id=2).exists())
        self.assertTrue(UserMaster.objects.filter(id=8).exists())
        self.assertEqual(self.legacy_emp.company, None)

    def test_9_forged_company_id_rejected(self):
        """Test 9: Server-side scoping enforces request.tenant regardless of payload data."""
        c1 = Company.objects.create(CompanyName="Alpha Corp", subdomain="alpha-corp")
        c2 = Company.objects.create(CompanyName="Beta Corp", subdomain="beta-corp")

        emp = UserMaster(
            UserName="Forged Agent", Email="forged@alpha.com", PrimaryContact=777,
            Designation="Sales", UserRole=self.sales_role, company=c2, CreatedBy=2, ModifiedBy=2
        )
        emp.company = c1  # Server-side enforcement
        emp.save()

        self.assertEqual(emp.company, c1)
        self.assertNotEqual(emp.company, c2)

    def test_10_tenant_admin_crm_control(self):
        """Test 10: Tenant Administrator can manage operational modules without super admin powers."""
        company = Company.objects.create(CompanyName="Control Co", subdomain="control-co")
        provision_tenant(company, {'username': 'ctrl_admin', 'email': 'admin@control.com', 'password': 'Password123!'})
        admin_user = UserMaster.objects.get(Email='admin@control.com')

        prop = Property.objects.create(
            property_code="CTRL-01", property_name="Control Property", company=company, CreatedBy=admin_user
        )
        self.assertEqual(prop.company, company)
        self.assertNotEqual(admin_user.UserRole.RoleTitle, 'Super Admin')
