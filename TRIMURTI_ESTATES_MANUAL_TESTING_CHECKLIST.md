# Trimurti Estates Multi-Tenant SaaS: Manual Testing Checklist

**Document Version:** 1.0  
**Status:** Operational QA & Security Verification Checklist  
**Associated Test Suite:** 42 Automated Unit & Security Tests Passing

---

## Instructions for QA Engineers
Perform manual testing using isolated test organizations (**Tenant A**, **Tenant B**, **Tenant C**) and separate test user accounts. Never use production or staging records for security attack testing.

---

## Section A: Super Admin Tests

| Test ID | Feature | Prerequisites | URL / Route | Role Required | Actions to Perform | Expected Result | Confirmation Method | Severity |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SA-01** | Super Admin Login | Valid Super Admin account | `/crm/login/` | Super Admin (User 2) | Enter super admin credentials and log in. | Successful login to global dashboard. | Redirects to home/superadmin dashboard. | **CRITICAL** |
| **SA-02** | Create New Tenant | Logged in as Super Admin | `/crm/companies/add/` | Super Admin | Fill in company name, email, contact, and admin details; submit. | Tenant created and automatically provisioned (`Active`). | Appears in company list; DataSources initialized. | **HIGH** |
| **SA-03** | Subdomain Uniqueness | Existing tenant `koltepatil` | `/crm/companies/add/` | Super Admin | Try creating another company with subdomain `koltepatil`. | Form validation error preventing duplicate subdomain. | Validation error message displayed. | **HIGH** |
| **SA-04** | Global Visibility | Multiple tenants with data | `/dashboard/superadmin/` | Super Admin | View Super Admin overview dashboard. | Displays aggregate totals across all companies. | Stats reflect total tenants, users, and properties. | **MEDIUM** |

---

## Section B: Tenant Admin & Staff Tests

| Test ID | Feature | Prerequisites | URL / Route | Role Required | Actions to Perform | Expected Result | Confirmation Method | Severity |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TA-01** | Tenant Login | Tenant A staff account | `/crm/login/` | Tenant User | Log in using Tenant A credentials. | Successful login scoped to Tenant A. | Dashboard shows only Tenant A metrics. | **CRITICAL** |
| **TA-02** | Employee Management | Logged in as Tenant Admin A | `/crm/users/` | Tenant Administrator | Add a new employee in Tenant A. | Employee created and bound to Tenant A. | Employee appears in user list with company=Tenant A. | **HIGH** |
| **TA-03** | Property Creation | Logged in as Tenant Admin A | `/crm/properties/add/` | Tenant Admin / Staff | Create a new property with public visibility enabled. | Property created and linked to Tenant A. | Appears in Tenant A property list. | **HIGH** |
| **TA-04** | Lead Isolation | Leads exist in Tenant A & B | `/crm/leads/` | Tenant A User | View lead list. | Only Tenant A leads are displayed. | Tenant B leads are absent. | **CRITICAL** |

---

## Section C: Public Website & Enquiry Tests

| Test ID | Feature | Prerequisites | URL / Route | Role Required | Actions to Perform | Expected Result | Confirmation Method | Severity |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **PW-01** | Subdomain Routing | Tenant A configured | `koltepatil.platform.com/portal/` | Public Visitor | Open Tenant A subdomain website. | Website loads with Tenant A custom branding colors and logo. | Branding matches Tenant A settings. | **HIGH** |
| **PW-02** | Public Properties | Published property in Tenant A | `/portal/properties/` | Public Visitor | View public property listings. | Only published Tenant A properties are shown. | Draft/Tenant B properties are excluded. | **CRITICAL** |
| **PW-03** | Enquiry Submission | Property or contact page open | `/portal/contact/` | Public Visitor | Submit public enquiry form. | Enquiry saved and automatically bound to Tenant A. | Enquiry appears in Tenant A CRM enquiries list. | **CRITICAL** |
| **PW-04** | Suspended Tenant | Tenant marked Suspended | `suspended.platform.com/` | Public Visitor | Open suspended tenant domain. | Request rejected or blocked. | Http404 / Suspended notice displayed. | **HIGH** |

---

## Section D: Multi-Tenant Isolation Attack Tests

| Test ID | Feature | Prerequisites | Action | Expected Result | Confirmation Method | Severity |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| **ISO-01** | Direct URL ID Manipulation | Authenticated as Tenant A user | Try opening Tenant B property URL (`/crm/properties/<tenant_b_prop_id>/`). | Access denied / object not found. | Returns HTTP 404 (`verify_tenant_ownership`). | **CRITICAL** |
| **ISO-02** | POST Payload Company ID Forgery | Authenticated as Tenant A user | Submit lead form injecting `company_id = 2` (Tenant B). | Company override ignored; lead bound to Tenant A. | Saved record has `company_id = Tenant A`. | **CRITICAL** |
| **ISO-03** | Subdomain Mismatch Access | Logged in as Tenant A user | Attempt accessing Tenant B subdomain workspace (`tenant-b.platform.com`). | Access blocked due to tenant mismatch. | Request flagged `tenant_mismatch`, access denied. | **CRITICAL** |
| **ISO-04** | Global Account Protection | Logged in as Tenant Admin A | Attempt modifying User ID 2 (`Thorve`) or assigning to Tenant A. | Operation blocked by server-side guards. | Permission denied / action rejected. | **CRITICAL** |
