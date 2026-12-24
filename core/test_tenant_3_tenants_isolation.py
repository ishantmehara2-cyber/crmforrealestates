from django.test import TestCase, Client
from django.urls import reverse
from core.models import Company, UserMaster, RoleMaster, Property, DataSource
from core.services.tenant_provisioning import provision_tenant


class ThreeTenantsIsolationTestCase(TestCase):
    """
    Tests complete independence and multi-tenant isolation across 3 distinct tenants:
    1. Tenant Creation / Provisioning
    2. Website Template Customization (Template 1, Template 2, Template 3)
    3. Property Creation & CRM / Public Portal Isolation
    """

    def setUp(self):
        self.client = Client()

        # Create Super Admin User
        self.super_role = RoleMaster.objects.create(RoleTitle="Super Admin", CreatedBy=1, ModifiedBy=1)
        self.super_admin = UserMaster.objects.create(
            id=2, UserName="superadmin", Email="super@platform.com", PrimaryContact=111,
            Designation="Super", UserRole=self.super_role, company=None, CreatedBy=1, ModifiedBy=1
        )

        # 1. Provision Tenant 1: Apex Realty (Subdomain: apex)
        self.company_1 = Company.objects.create(
            CompanyName="Apex Realty", subdomain="apex", provisioning_status="Pending"
        )
        provision_tenant(self.company_1, {
            'username': 'apex_admin',
            'email': 'admin@apexrealty.com',
            'password': 'Password123!',
            'mobile': '9000000001',
            'designation': 'Tenant Administrator'
        })
        self.user_1 = UserMaster.objects.get(Email='admin@apexrealty.com')

        # 2. Provision Tenant 2: Beacon Properties (Subdomain: beacon)
        self.company_2 = Company.objects.create(
            CompanyName="Beacon Properties", subdomain="beacon", provisioning_status="Pending"
        )
        provision_tenant(self.company_2, {
            'username': 'beacon_admin',
            'email': 'admin@beaconproperties.com',
            'password': 'Password123!',
            'mobile': '9000000002',
            'designation': 'Tenant Administrator'
        })
        self.user_2 = UserMaster.objects.get(Email='admin@beaconproperties.com')

        # 3. Provision Tenant 3: Crown Estates (Subdomain: crown)
        self.company_3 = Company.objects.create(
            CompanyName="Crown Estates", subdomain="crown", provisioning_status="Pending"
        )
        provision_tenant(self.company_3, {
            'username': 'crown_admin',
            'email': 'admin@crownestates.com',
            'password': 'Password123!',
            'mobile': '9000000003',
            'designation': 'Tenant Administrator'
        })
        self.user_3 = UserMaster.objects.get(Email='admin@crownestates.com')

    def test_1_independent_website_template_selection(self):
        """Test that each tenant can select their website template independently."""
        # Tenant 1 sets Template 1
        self.company_1.website_template = 'template_1'
        self.company_1.save()

        # Tenant 2 sets Template 2
        self.company_2.website_template = 'template_2'
        self.company_2.save()

        # Tenant 3 sets Template 3
        self.company_3.website_template = 'template_3'
        self.company_3.save()

        self.assertEqual(self.company_1.website_template, 'template_1')
        self.assertEqual(self.company_2.website_template, 'template_2')
        self.assertEqual(self.company_3.website_template, 'template_3')

    def test_2_independent_property_creation_and_isolation(self):
        """Test properties created in Tenant 1, 2, 3 remain strictly isolated in CRM & Portal."""
        # Create Property for Tenant 1
        p1 = Property.objects.create(
            property_code="PROP-APEX-01", property_name="Apex Heights Luxury Towers",
            company=self.company_1, IsActive=True, crm_visibility=True
        )

        # Create Property for Tenant 2
        p2 = Property.objects.create(
            property_code="PROP-BEACON-01", property_name="Beacon Bayfront Apartments",
            company=self.company_2, IsActive=True, crm_visibility=True
        )

        # Create Property for Tenant 3
        p3 = Property.objects.create(
            property_code="PROP-CROWN-01", property_name="Crown Royal Villas",
            company=self.company_3, IsActive=True, crm_visibility=True
        )

        # Test Tenant 1 Portal Home
        res_1 = self.client.get('/portal/', HTTP_HOST='apex.localhost:8001')
        self.assertEqual(res_1.status_code, 200)
        self.assertTemplateUsed(res_1, "portal/index.html")
        self.assertIn("Apex Heights Luxury Towers", res_1.content.decode('utf-8'))
        self.assertNotIn("Beacon Bayfront Apartments", res_1.content.decode('utf-8'))
        self.assertNotIn("Crown Royal Villas", res_1.content.decode('utf-8'))

        # Test Tenant 2 Portal Home (Template 2)
        self.company_2.website_template = 'template_2'
        self.company_2.save()

        res_2 = self.client.get('/portal/', HTTP_HOST='beacon.localhost:8001')
        self.assertEqual(res_2.status_code, 200)
        self.assertTemplateUsed(res_2, "portal/index_template2.html")
        self.assertIn("Beacon Bayfront Apartments", res_2.content.decode('utf-8'))
        self.assertNotIn("Apex Heights Luxury Towers", res_2.content.decode('utf-8'))
        self.assertNotIn("Crown Royal Villas", res_2.content.decode('utf-8'))

        # Test Tenant 3 Portal Home (Template 3)
        self.company_3.website_template = 'template_3'
        self.company_3.save()

        res_3 = self.client.get('/portal/', HTTP_HOST='crown.localhost:8001')
        self.assertEqual(res_3.status_code, 200)
        self.assertTemplateUsed(res_3, "portal/index_template3.html")
        self.assertIn("Crown Royal Villas", res_3.content.decode('utf-8'))
        self.assertNotIn("Apex Heights Luxury Towers", res_3.content.decode('utf-8'))
        self.assertNotIn("Beacon Bayfront Apartments", res_3.content.decode('utf-8'))

    def test_3_public_property_list_isolation(self):
        """Test public_property_list returns strictly only the tenant's properties."""
        p1 = Property.objects.create(
            property_code="P1", property_name="Apex Unique Villa", company=self.company_1, IsActive=True
        )
        p2 = Property.objects.create(
            property_code="P2", property_name="Beacon Unique Suite", company=self.company_2, IsActive=True
        )

        res_1 = self.client.get('/portal/properties/', HTTP_HOST='apex.localhost:8001')
        self.assertEqual(res_1.status_code, 200)
        content_1 = res_1.content.decode('utf-8')
        self.assertIn("Apex Unique Villa", content_1)
        self.assertNotIn("Beacon Unique Suite", content_1)

        res_2 = self.client.get('/portal/properties/', HTTP_HOST='beacon.localhost:8001')
        self.assertEqual(res_2.status_code, 200)
        content_2 = res_2.content.decode('utf-8')
        self.assertIn("Beacon Unique Suite", content_2)
        self.assertNotIn("Apex Unique Villa", content_2)
