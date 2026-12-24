from django.test import TestCase
from django.utils import timezone
from core.models import (
    Company, UserMaster, RoleMaster, Property, AlphaData,
    DirectEnquiry, Assignment, DataSource, Campaign
)
from rental.models import RentalRenewal
from dashboard.models import DashboardStats


class MultiTenancyModelExtensionsTestCase(TestCase):

    def setUp(self):
        # Create test company
        self.company = Company.objects.create(
            CompanyName="Test Tenant Realty",
            CompanyWebsite="https://testtenant.com"
        )

        # Create test role
        self.role = RoleMaster.objects.create(
            RoleTitle="Sales Exec",
            RoleDescription="Sales Role",
            CreatedBy=1,
            ModifiedBy=1
        )

        # Create test user linked to company
        self.user = UserMaster.objects.create(
            UserName="test_sales",
            Email="sales@testtenant.com",
            Password="hashed_password",
            PrimaryContact=9876543210,
            Designation="Sales",
            UserRole=self.role,
            company=self.company,
            CreatedBy=1,
            ModifiedBy=1
        )

    def test_company_subdomain_auto_generation(self):
        """Test that Company auto-generates a clean slugified subdomain on save."""
        self.assertIsNotNone(self.company.subdomain)
        self.assertEqual(self.company.subdomain, "test-tenant-realty")

    def test_usermaster_company_relationship(self):
        """Test UserMaster relationship with Company."""
        self.assertEqual(self.user.company, self.company)
        self.assertIn(self.user, self.company.users.all())

    def test_assignment_company_relationship(self):
        """Test Assignment company relationship added in core.0032."""
        alpha = AlphaData.objects.create(
            customer_name="John Doe",
            customer_email="john@example.com",
            company=self.company,
            CreatedBy=self.user
        )
        assignment = Assignment.objects.create(
            company=self.company,
            alpha_data=alpha,
            assign_to=self.user,
            assign_by=self.user,
            remark="Test task assignment"
        )
        self.assertEqual(assignment.company, self.company)
        self.assertIn(assignment, self.company.assignments.all())

    def test_dashboard_stats_company_relationship(self):
        """Test DashboardStats company relationship added in dashboard.0002."""
        stats = DashboardStats.objects.create(
            company=self.company,
            date=timezone.now().date(),
            total_sale_persons=5,
            total_campaigns=2,
            total_topics=3,
            total_leads=20,
            total_lead_value=5000000,
            total_lead_proposals=4,
            status_counts={"Pending": 10, "Closed": 10}
        )
        self.assertEqual(stats.company, self.company)
        self.assertIn(stats, self.company.dashboard_stats.all())

    def test_alphadata_is_test_default(self):
        """Test AlphaData is_test field default value (False)."""
        lead = AlphaData.objects.create(
            customer_name="Real Lead",
            customer_email="real@example.com",
            company=self.company,
            CreatedBy=self.user
        )
        self.assertFalse(lead.is_test)

        test_lead = AlphaData.objects.create(
            customer_name="Test Lead",
            is_test=True,
            CreatedBy=self.user
        )
        self.assertTrue(test_lead.is_test)
        self.assertIsNone(test_lead.company)

    def test_directenquiry_is_test_default(self):
        """Test DirectEnquiry is_test field default value (False)."""
        enquiry = DirectEnquiry.objects.create(
            customer_name="Real Enquiry",
            customer_mobile="9876543210",
            company=self.company,
            CreatedBy=self.user
        )
        self.assertFalse(enquiry.is_test)

        test_enquiry = DirectEnquiry.objects.create(
            customer_name="Test Enquiry",
            customer_mobile="0000000000",
            is_test=True,
            CreatedBy=self.user
        )
        self.assertTrue(test_enquiry.is_test)

    def test_rental_renewal_company_relationship(self):
        """Test RentalRenewal company relationship."""
        rental = RentalRenewal.objects.create(
            tenant_name="Tenant A",
            tenant_mobile="9998887770",
            owner_name="Owner B",
            owner_mobile="9998887771",
            start_date=timezone.now().date(),
            total_months=11,
            company=self.company
        )
        self.assertEqual(rental.company, self.company)
        self.assertIn(rental, self.company.rental_renewals.all())

    def test_nullable_compatibility_unassigned_records(self):
        """Test that unassigned records with company=None remain completely valid."""
        unassigned_alpha = AlphaData.objects.create(customer_name="Unassigned", CreatedBy=self.user)
        unassigned_assignment = Assignment.objects.create(remark="Unassigned Task")
        unassigned_stats = DashboardStats.objects.create(
            date=timezone.now().date(),
            total_sale_persons=0,
            total_campaigns=0,
            total_topics=0,
            total_leads=0,
            total_lead_value=0,
            total_lead_proposals=0
        )

        self.assertIsNone(unassigned_alpha.company)
        self.assertIsNone(unassigned_assignment.company)
        self.assertIsNone(unassigned_stats.company)
