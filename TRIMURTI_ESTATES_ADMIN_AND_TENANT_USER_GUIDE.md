# Trimurti Estates Multi-Tenant SaaS: Admin & Tenant User Guide

**Document Version:** 1.0  
**Target Audience:** Super Administrators, Tenant Administrators, and CRM Staff Users  
**Status:** Operational Operating Manual

---

## 1. Super Admin Operating Guide

The Super Administrator operates at the global platform level (`company_id = NULL`), maintaining administrative control across all tenant organizations.

### A. Logging In as Super Admin
1. **URL:** Navigate to `https://platformdomain.com/crm/login/` (or local development equivalent).
2. **Credentials:** Log in using the designated global Super Admin account (e.g., User ID 2 `Thorve`).
3. **Dashboard:** Access the Super Admin Console / Dashboard (`/dashboard/superadmin/`).

### B. Company Management & Tenant Provisioning
1. **Menu Path:** Super Admin Console → Companies / Tenants.
2. **Action:** Click "Add Company" / "New Tenant".
3. **Required Details:**
   - Company Name (e.g. *Apex Realty*)
   - Company Email & Contact Number
   - Subdomain Slug (e.g. *apex*)
   - Custom Domain (optional)
   - Company Logo & Branding (primary color, secondary color)
4. **Tenant Administrator Setup:** Enter initial admin name, email, and secure temporary password.
5. **Expected Result:** The company is automatically provisioned (`provisioning_status = 'Active'`), default lead data sources are initialized, and the tenant admin account is created.

### C. Tenant Status Control & Monitoring
- Super Admin can view all registered tenant companies, inspect tenant employee counts, review lead metrics, and suspend or activate tenant status (`provisioning_status`). Suspended tenants are instantly blocked from accessing their CRM and public tenant websites.

---

## 2. Tenant Administrator Operating Guide

Tenant Administrators operate entirely within their own isolated company workspace (`company_id = request.tenant`).

### A. Tenant Login & Subdomain Access
1. **URL:** Navigate to the company subdomain (`https://apex.platformdomain.com/crm/login/`).
2. **Authentication:** Log in using the company administrator credentials.
3. **Workspace Scoping:** The session binds the user to their organization. The dashboard metrics, property listings, leads, and reports display only data belonging to that company.

### B. Employee Management & RBAC
1. **Menu Path:** CRM Sidebar → User Management / Employees (`/crm/users/`).
2. **Adding Employees:** Click "Add User", fill out employee details (name, email, primary contact, designation), and select an appropriate role (*Sales Executive*, *Property Manager*, *Rental Manager*).
3. **Deactivation:** Tenant admins can deactivate staff accounts. Deactivated employees lose access immediately.
4. **Security Restrictions:** Tenant admins can manage users *only* within their own company and cannot create Super Admin accounts or assign global privileges.

### C. Property Management & Publication Workflow
1. **Menu Path:** CRM Sidebar → Properties (`/crm/properties/`).
2. **Adding Properties:** Click "Add Property". Enter property title, category (*residential* / *commercial*), unit type, pricing, location details, and contact info.
3. **Publication Workflow:** Set `crm_visibility = True` and `IsActive = True` to publish properties to the tenant's public-facing website. Draft or private properties remain hidden from public visitors.

### D. Lead, Enquiry & Assignment Management
1. **Menu Path:** CRM Sidebar → Leads (`AlphaData`) & Direct Enquiries (`/crm/leads/`).
2. **Lead Capture:** Inbound enquiries from the public tenant website automatically bind to `request.tenant`.
3. **Task Assignment:** Assign leads to sales executives with structured remarks and follow-up tracking.

### E. Rental Management & Renewals
1. **Menu Path:** Rental Management (`/rentals/`).
2. **Lease Tracking:** Manage active lease agreements, expiration dates, owner/tenant contact info, and lease renewal reminders while preserving external sourcing agent credit (`agent_id`).

### F. Website Branding Administration
1. **Menu Path:** CRM Settings / Branding (`/crm/settings/branding/`).
2. **Customization:** Manage company logo, website title, primary/secondary theme colors, about information, and contact details. Changes reflect immediately on the tenant's public website.
