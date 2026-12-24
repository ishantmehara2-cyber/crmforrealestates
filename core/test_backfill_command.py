from django.test import TestCase
from django.core.management import call_command, CommandError
from django.utils import timezone
from core.models import (
    Company, UserMaster, RoleMaster, Property, AlphaData,
    DirectEnquiry, Assignment
)
from rental.models import RentalRenewal
from dashboard.models import DashboardStats


class BackfillTenantDataCommandTestCase(TestCase):

    def setUp(self):
        # Create test companies
        self.c1 = Company.objects.create(id=1, CompanyName="Kolte-Patil Developers")
        self.c2 = Company.objects.create(id=2, CompanyName="Lodha Developers")
        self.c3 = Company.objects.create(id=3, CompanyName="Trimurti Estates")
        self.c4 = Company.objects.create(id=4, CompanyName="Brijesh Kumar")
        self.agent_comp = Company.objects.create(id=5, CompanyName="Suraj Agent", CompanySector="Real Estate Agent")

        # Create role
        self.role = RoleMaster.objects.create(RoleTitle="Role1", CreatedBy=1, ModifiedBy=1)

        # Create system users (ID 2 & 8)
        self.sys_admin = UserMaster.objects.create(
            id=2, UserName="sysadmin", Email="sysadmin@test.com",
            PrimaryContact=111, Designation="Developer", UserRole=self.role, CreatedBy=1, ModifiedBy=1
        )
        self.api_user = UserMaster.objects.create(
            id=8, UserName="api_user", Email="api@test.com",
            PrimaryContact=222, Designation="API", UserRole=self.role, CreatedBy=1, ModifiedBy=1
        )

        # Create tenant users
        self.tenant_user = UserMaster.objects.create(
            id=6, UserName="ravi", Email="ravi@test.com",
            PrimaryContact=333, Designation="Sales", UserRole=self.role, company=self.c3, CreatedBy=1, ModifiedBy=1
        )

    def test_1_dry_run_produces_no_writes(self):
        """Test that --dry-run performs zero writes to the database."""
        # Create an unassigned rental record
        rental = RentalRenewal.objects.create(
            tenant_name="Tenant DryRun", tenant_mobile="123",
            owner_name="Owner", owner_mobile="456", start_date=timezone.now().date(),
            total_months=11, agent=self.agent_comp, company=None
        )

        # Execute in dry-run mode with expected_rental_count=1
        call_command('backfill_tenant_data', '--dry-run', '--expected-rental-count=1')

        # Refresh and verify company_id remains None
        rental.refresh_from_db()
        self.assertIsNone(rental.company)

    def test_2_existing_company_assignments_preserved(self):
        """Test that existing non-null company_id relationships are never overwritten."""
        lead = AlphaData.objects.create(
            customer_name="Preserved Lead", customer_mobile="9876543210",
            company=self.c1, CreatedBy=self.tenant_user  # Linked to Company 1
        )

        call_command('backfill_tenant_data', '--expected-rental-count=0')

        lead.refresh_from_db()
        self.assertEqual(lead.company, self.c1)  # Preserved as Company 1, NOT changed to 3!

    def test_3_repeated_execution_is_safe_and_idempotent(self):
        """Test that running the command multiple times yields the exact same idempotent state."""
        RentalRenewal.objects.create(
            tenant_name="Idempotent Tenant", tenant_mobile="123",
            owner_name="Owner", owner_mobile="456", start_date=timezone.now().date(),
            total_months=11, agent=self.agent_comp, company=None
        )

        # Run 1st time
        call_command('backfill_tenant_data', '--expected-rental-count=1')
        comp_count_1 = Company.objects.get(id=1).subdomain

        # Run 2nd time
        call_command('backfill_tenant_data', '--expected-rental-count=1')
        comp_count_2 = Company.objects.get(id=1).subdomain

        self.assertEqual(comp_count_1, "koltepatil")
        self.assertEqual(comp_count_2, "koltepatil")

    def test_4_system_accounts_remain_global(self):
        """Test that system accounts (User 2 & User 8) remain with company_id = NULL."""
        call_command('backfill_tenant_data', '--expected-rental-count=0')

        self.sys_admin.refresh_from_db()
        self.api_user.refresh_from_db()
        self.assertIsNone(self.sys_admin.company)
        self.assertIsNone(self.api_user.company)

    def test_5_test_records_are_preserved(self):
        """Test that test records are flagged is_test=True and preserved without deletion."""
        test_lead = AlphaData.objects.create(
            id=14, customer_name="Test111", customer_mobile="9870548275",
            CreatedBy=self.tenant_user
        )

        call_command('backfill_tenant_data', '--expected-rental-count=0')

        test_lead.refresh_from_db()
        self.assertTrue(test_lead.is_test)
        self.assertTrue(AlphaData.objects.filter(id=14).exists())

    def test_6_unresolved_ownership_remains_null(self):
        """Test that leads without ownership evidence remain company_id = NULL."""
        unresolved_lead = AlphaData.objects.create(
            id=999, customer_name="Unresolved", customer_mobile="0000000000",
            CreatedBy=None
        )

        call_command('backfill_tenant_data', '--expected-rental-count=0')

        unresolved_lead.refresh_from_db()
        self.assertIsNone(unresolved_lead.company)

    def test_7_rental_agent_id_remains_unchanged(self):
        """Test that RentalRenewal company_id is populated while agent_id remains completely unchanged."""
        rental = RentalRenewal.objects.create(
            tenant_name="Tenant Rental", tenant_mobile="123",
            owner_name="Owner", owner_mobile="456", start_date=timezone.now().date(),
            total_months=11, agent=self.agent_comp, company=None
        )

        call_command('backfill_tenant_data', '--expected-rental-count=1')

        rental.refresh_from_db()
        self.assertEqual(rental.company, self.c3)  # company set to 3
        self.assertEqual(rental.agent, self.agent_comp)  # agent_id PRESERVED as 5!

    def test_8_conflicting_ownership_causes_safe_skipping(self):
        """Test that cross-tenant assignment conflicts are skipped safely without raising unhandled crashes."""
        other_user = UserMaster.objects.create(
            id=3, UserName="medha", Email="medha@test.com", PrimaryContact=444,
            Designation="Sales", UserRole=self.role, company=self.c1, CreatedBy=1, ModifiedBy=1
        )

        c3_lead = AlphaData.objects.create(customer_name="C3 Lead", company=self.c3, CreatedBy=self.tenant_user)

        # Conflict: Lead belongs to Company 3, but assigned to user belonging to Company 1
        conflict_assignment = Assignment.objects.create(
            alpha_data=c3_lead, assign_to=other_user, assign_by=self.tenant_user, company=None
        )

        call_command('backfill_tenant_data', '--expected-rental-count=0')

        conflict_assignment.refresh_from_db()
        # Skipped due to conflict -> company_id remains None
        self.assertIsNone(conflict_assignment.company)

    def test_9_invalid_company_id_is_rejected(self):
        """Test that passing an invalid --company-id raises CommandError."""
        with self.assertRaises(CommandError):
            call_command('backfill_tenant_data', '--company-id=9999', '--expected-rental-count=0')

    def test_10_rental_count_mismatch_stops_execution(self):
        """Test that an unexpected RentalRenewal record count stops execution and raises CommandError."""
        RentalRenewal.objects.create(
            tenant_name="Tenant A", tenant_mobile="123", owner_name="O", owner_mobile="4",
            start_date=timezone.now().date(), total_months=11
        )
        # 1 rental exists, but expected is 288
        with self.assertRaises(CommandError):
            call_command('backfill_tenant_data', '--expected-rental-count=288')
