# Corrected Multi-Tenancy Audit Report

**Project:** Trimurti Estates CRM & Portal (`TrimurtiEstatesForServer`)  
**Audit Date:** February 2026  
**Status:** Verification & Re-Audit Complete (No code changes executed)

---

## 1. Executive Summary & Correction of Audit Discrepancies

A comprehensive re-verification of the project source code and database structure was conducted against the uploaded source code in `TrimurtiEstatesForServer`.

### Key Root Cause of Previous Discrepancies
The project is currently in a **partially-migrated state** where there is a divergence between the **Python Source Code** and the **Production SQL Database Dump (`trimurtiestate.sql`)**:

1. **In the Python Source Code (`core/models.py`, `CRM/settings.py`, `core/middleware.py`):**
   - The `Company` model **DOES** contain `subdomain`, `custom_domain`, and `logo` fields (added in migration file `0025_customer_campaign_company_company_custom_domain_and_more.py`).
   - The `UserMaster` model **DOES** contain a `company = models.ForeignKey('Company', ...)` field.
   - The middleware file `core/middleware.py` **DOES** exist and contains `TenantMiddleware`.
   - `CRM/settings.py` **DOES** register `"core.middleware.TenantMiddleware"` in the `MIDDLEWARE` list.

2. **In the Production Database SQL Dump (`trimurtiestate.sql`):**
   - The table `core_company` **DOES NOT** have `subdomain`, `custom_domain`, or `logo` columns.
   - The table `core_usermaster` **DOES NOT** have a `company_id` column.
   - The tables `core_campaign`, `core_datasource`, and `core_importtrack` **DO NOT** have `company_id` columns.
   - The `django_migrations` table records applied migrations only up to `0017_company_companycontactno` for `core`, and `0003` for `rental`. Migrations `0018` through `0031` have **never been executed** on the database dump.

### Verification Matrix Summary

| Component / Feature | Python Model / Code Status | `trimurtiestate.sql` DB Status | Status Summary |
| :--- | :--- | :--- | :--- |
| **`Company.subdomain`** | Present in `core/models.py` | Column missing in `core_company` | Code written, DB migration pending |
| **`Company.custom_domain`** | Present in `core/models.py` | Column missing in `core_company` | Code written, DB migration pending |
| **`UserMaster.company`** | Present in `core/models.py` | Column missing in `core_usermaster` | Code written, DB migration pending |
| **`Campaign.company`** | Present in `core/models.py` | Column missing in `core_campaign` | Code written, DB migration pending |
| **`DataSource.company`** | Present in `core/models.py` | Column missing in `core_datasource` | Code written, DB migration pending |
| **`ImportTrack.company`** | Present in `core/models.py` | Column missing in `core_importtrack` | Code written, DB migration pending |
| **`Property.company`** | Present in `core/models.py` | Column `company_id` present | Fully in sync |
| **`AlphaData.company`** | Present in `core/models.py` | Column `company_id` present | Fully in sync |
| **`DirectEnquiry.company`** | Present in `core/models.py` | Column `company_id` present | Fully in sync |
| **`RentalRenewal.company`** | Present in `rental/models.py` | Column `agent_id` present (`company_id` missing) | Code written, DB migration pending |
| **`TenantMiddleware`** | File exists at `core/middleware.py` | N/A | Present in project |
| **`settings.MIDDLEWARE`** | Registered in `CRM/settings.py` | N/A | Present in project |

---

## 2. Complete Model Inventory & Tenant Isolation Audit

Every model across all four Django applications (`core`, `rental`, `rawdata`, `dashboard`) was inspected.

### Classification Categories:
- **Category A: Direct Tenant Models (Require/Have `company` FK)**
- **Category B: Indirect / Cascaded Tenant Models (Isolated via Parent FK)**
- **Category C: Missing Tenant Isolation (Require New `company` FK)**
- **Category D: Global Master / Reference Data (Shared Across Tenants)**

---

### Detailed Audit Table Across All Apps

#### App: `core`

| Model | Python Status | SQL Dump Status | Classification | Multi-Tenancy Requirement & Action Needed |
| :--- | :--- | :--- | :--- | :--- |
| `Company` | Has `subdomain`, `custom_domain` | Missing columns | **Root Tenant Entity** | Root tenant model. Apply migration to add `subdomain` & `custom_domain` to DB. |
| `UserMaster` | Has `company` FK | Missing `company_id` | **Category A** | Primary User-Tenant mapping. Apply migration to DB. Filter all user views by `request.tenant`. |
| `RoleMaster` | Global | No `company_id` | **Category D** | Standard system roles (Sales Exec, Admin). Keep global, or add optional `company` FK for custom roles. |
| `Topic` | Global | No `company_id` | **Category D** | Shared lead classification topic. Keep global or add optional tenant scoping. |
| `SectorMaster` | Global | No `company_id` | **Category D** | Global reference data for company sectors. Shared across tenants. |
| `LeadProposal` | Global | No `company_id` | **Category D** | Shared proposal title taxonomy. |
| `Amenity` | Global | No `company_id` | **Category D** | Global master property amenities (Pool, Gym, Lift). |
| `StatusMaster` | Global | No `company_id` | **Category D** | Global lead lifecycle status (New, Interested, Closed). Shared taxonomy. |
| `SubStatusMaster` | Global | No `company_id` | **Category D** | Global lead sub-status definitions. Shared taxonomy. |
| `DataSource` | Has `company` FK | Missing `company_id` | **Category A** | Direct tenant lead source configuration. Apply migration to DB. |
| `Campaign` | Has `company` FK | Missing `company_id` | **Category A** | Direct tenant campaign configuration. Apply migration to DB. |
| `ImportTrack` | Has `company` FK | Missing `company_id` | **Category A** | File import track records. Apply migration to DB. |
| `Property` | Has `company` FK | Column `company_id` exists | **Category A** | Real estate listings. Filter all list/detail views by `request.tenant`. |
| `PropertyMedia` | Linked to `Property` | Linked to `core_property` | **Category B** | Isolated via `property.company`. |
| `PropertySyncLog` | Linked to `Property` | Table missing in SQL | **Category B** | Isolated via `property.company`. Apply migration. |
| `AlphaData` | Has `company` FK | Column `company_id` exists | **Category A** | Core lead database. Filter all lead queries strictly by `request.tenant`. |
| `DirectEnquiry` | Has `company` FK | Column `company_id` exists | **Category A** | Inbound website enquiries. Route directly to tenant `company`. |
| `Assignment` | Linked to `AlphaData` & `UserMaster` | No direct `company_id` | **Category C** | **Action Required:** Add direct `company` FK to `Assignment` to enforce fast tenant filtering and prevent cross-tenant lead leaks during reassignment. |
| `AssignmentHistory` | Linked to `Assignment` | No direct `company_id` | **Category B** | Isolated via `assignment.company`. |
| `Attend` | Linked to `Assignment` | No direct `company_id` | **Category C** | Follow-up logs & call tracking. **Action Required:** Filter queries via `assignment.alpha_data.company` or add direct `company` FK. |
| `AttendHistory` | Linked to `Attend` | No direct `company_id` | **Category B** | Isolated via `attend.assignment`. |

---

#### App: `rental`

| Model | Python Status | SQL Dump Status | Classification | Multi-Tenancy Requirement & Action Needed |
| :--- | :--- | :--- | :--- | :--- |
| `RentalRenewal` | Has `agent` & `company` FK | Has `agent_id`, missing `company_id` | **Category A** | Tenant lease agreements. Apply migration to add `company_id` to DB. Map existing `agent_id` to `company_id`. |
| `RentalDocument` | Linked to `RentalRenewal` | Linked to `rental_rentalrenewal` | **Category B** | Isolated via `rental.company`. |
| `RentalComment` | Linked to `RentalRenewal` | Table missing in SQL | **Category B** | Isolated via `rental.company`. Apply migration. |

---

#### App: `rawdata`

| Model | Python Status | SQL Dump Status | Classification | Multi-Tenancy Requirement & Action Needed |
| :--- | :--- | :--- | :--- | :--- |
| `RawDataSource` | Global taxonomy | Table missing in SQL | **Category D** | Raw data classification choices. Keep global. |
| `Segment` | Global taxonomy | Table missing in SQL | **Category D** | Industry segment taxonomy. Keep global. |
| `Subsegment` | Global taxonomy | Table missing in SQL | **Category D** | Industry sub-segment taxonomy. Keep global. |
| `Designation` | Global taxonomy | Table missing in SQL | **Category D** | Contact designation master. Keep global. |
| `UtilityFileUpload` | Linked to `UploadedBy` | Table missing in SQL | **Category C** | **Action Required:** Add `company` FK to `UtilityFileUpload`. Scopes bulk raw data file uploads to active tenant. |
| `Country`, `State`, `City` | Geographic master | Tables missing in SQL | **Category D** | Master location tables. Keep global. |
| `RawData` | No `company` FK | Table missing in SQL | **Category C** | **Action Required:** Add `company` FK to `RawData`. Prevents raw unassigned lead dumps from leaking across tenants. |
| `RawDataAlphaDataLink` | Junction table | Table missing in SQL | **Category B** | Junction table. Isolated via `raw_data.company` and `alpha_data.company`. |

---

#### App: `dashboard`

| Model | Python Status | SQL Dump Status | Classification | Multi-Tenancy Requirement & Action Needed |
| :--- | :--- | :--- | :--- | :--- |
| `DashboardStats` | Aggregated stats | Table exists, no `company_id` | **Category C** | **Action Required:** Add `company` FK to `DashboardStats`. Daily aggregated sales stats must be recorded per-tenant rather than merged globally. |

---

## 3. Pre-Migration Database Relationship & Data Analysis

An inspection of `trimurtiestate.sql` revealed the exact state of existing database records:

### Current DB Records Count
- `core_company`: **8 records** (e.g., ID 1: 'Kolte-Patil Developers', ID 2: 'Lodha Developers', ID 3: 'Amit', ID 4: 'Brijesh Kumar', ID 5: 'Suraj', ID 6: 'Mr. Pavde', ID 7: 'Hardik', ID 8: 'Mahendra Koli').
- `core_usermaster`: **1 record** (ID 1: 'admin', Email: 'admin@trimurtiestate.com').
- `core_property`: **1 record** (ID 1: `company_id` = 2, 'Lodha Developers').
- `core_alphadata`: **1 record** (ID 1: `company_id` = 1, `company_root_id` = 1).
- `core_directenquiry`: **2 records** (ID 1: `company_id` = 2, ID 2: `company_id` = 3).
- `rental_rentalrenewal`: **3 records** (`agent_id` = 1, `agent_id` = 2).

### Data Backfill Strategy Before Applying Migrations
1. **User Table Backfill:** User ID 1 (`admin@trimurtiestate.com`) currently has `company_id = NULL`. Before enforcing tenant checks, User 1 must either be designated as a **Superadmin / System User** (with access to all companies) or assigned to a default primary `Company` (e.g. ID 1).
2. **Campaign, DataSource, ImportTrack Backfill:** Any existing records in `core_campaign`, `core_datasource`, and `core_importtrack` with `NULL` company must be populated with a default company ID before foreign keys are enforced.
3. **Rental Renewal Backfill:** `rental_rentalrenewal` has 3 existing records with `agent_id` populated. A data migration must copy `agent_id` into `company_id` so no rental agreement loses its tenant association.
4. **Subdomain Generation:** Run a python script to generate clean subdomains for all 8 existing companies in `core_company` (e.g., `kolte-patil-developers`, `lodha-developers`, `amit`, `brijesh-kumar`, etc.).

---

## 4. Views, APIs, and Authentication Functions Audit

Every view function and API endpoint across all 4 applications was audited for tenant isolation requirements.

### A. Authentication & Session Management (`core/views.py`)
1. `login_user`:
   - Checks `UserMaster.objects.filter(Email=email, IsActive=True)`.
   - Stores `request.session['user_email'] = user.Email`.
   - **Requirement:** Must attach `user.company_id` to session (`request.session['company_id'] = user.company_id`).
2. `get_logged_in_user`:
   - Helper function used by almost every view to retrieve current user.
   - **Requirement:** Must verify user's company and expose `request.tenant`.

### B. Core CRM Views (`core/views.py`)
1. **Lead Management:**
   - `alpha_data_list`, `alphadatalist`, `alpha_edit`: Currently queries `AlphaData.objects.all()`.
   - **Requirement:** Must filter by `AlphaData.objects.filter(company=request.tenant)`.
2. **Assignments & Follow-ups:**
   - `my_assignments`, `assignment_detail`, `assignment_detail_edit`, `reassign_alphadata`, `auto_assign_to_sales_executives`:
   - **Requirement:** Restrict assignments and sales executive lists to users within `request.tenant`.
3. **Properties & Inventories:**
   - `property_list`, `add_property`, `edit_property`, `get_available_properties`, `get_all_properties`, `get_properties_by_company`:
   - **Requirement:** Filter property selection dropdowns and lists by `company=request.tenant`.
4. **Direct Enquiries:**
   - `direct_enquiry_list`, `add_direct_enquiry`, `edit_direct_enquiry`, `export_direct_enquiry_excel`:
   - **Requirement:** Filter enquiries by `company=request.tenant`.
5. **Campaigns & Data Sources:**
   - `campaign_list`, `campaign_add`, `campaign_edit`, `datasource`, `datasource_add`, `datasource_edit`:
   - **Requirement:** Scope campaigns and data sources to `request.tenant`.
6. **User & Salesperson Management:**
   - `user_list`, `add_user_master`, `edit_user_master`, `admin_salesperson_list`, `admin_salesperson_detail`:
   - **Requirement:** Superadmins can view/switch across companies. Tenant Admins can only see users within their own company.

### C. Rental Management Views (`rental/views.py`)
1. `rental_list`, `rental_create`, `rental_update`, `rental_dashboard`:
   - Currently queries `RentalRenewal.objects.all()`.
   - **Requirement:** Filter strictly by `RentalRenewal.objects.filter(company=request.tenant)`.
2. `rental_bulk_upload`, `rental_bulk_confirm`:
   - CSV bulk upload creates rental records.
   - **Requirement:** Automatically assign uploaded rental agreements to `request.tenant`.

### D. Bulk Raw Data Views (`rawdata/views.py`)
1. `utility_file_upload_list`, `utility_file_upload_add`, `utility_file_upload_view`:
   - Handles bulk CSV imports.
   - **Requirement:** Scope file uploads to `request.tenant`.
2. `rawdata_list`, `move_rawdata_to_alphadata`:
   - Converts raw contacts into `AlphaData` leads.
   - **Requirement:** Ensure target `AlphaData` records inherit `request.tenant`.

### E. Dashboard Views (`dashboard/views.py`)
1. `superadmin_dashboard`: Cross-tenant summary for Superusers.
2. `admin_dashboard`: Main dashboard for company admins.
   - Currently calculates global totals (`Property.objects.all()`, `AlphaData.objects.all()`).
   - **Requirement:** Filter all counts, charts, and metrics by `company=request.tenant`.
3. `salesperson_detail`: Performance stats for a specific salesperson.
   - **Requirement:** Ensure salesperson belongs to `request.tenant`.

### F. REST APIs & Public Portal (`core/serializers.py`, `core/views.py`)
1. `DirectEnquirySerializer` (`core/serializers.py`):
   - Line 55 contains hardcoded user lookup: `api_user = UserMaster.objects.get(id=8)`.
   - **Requirement:** Replace hardcoded ID with tenant-aware fallback user or tenant system user.
2. `api_create_enquiry`: Inbound REST API.
   - **Requirement:** Accept tenant identification via subdomain, `X-Tenant-ID` header, or API token.
3. Public Portal (`portal_home`, `public_property_list`, `public_property_detail`):
   - Resolves tenant via URL subdomain (e.g. `lodha.trimurtiestate.com`).
   - **Requirement:** Render branded listings and contact details for that specific tenant company.

### G. Background Crons (`dashboard/crons.py`)
1. `LeadReminderCron`:
   - Queries `Assignment.objects.filter(is_active=True, assign_ts__lte=...)`.
   - **Requirement:** Retain global execution for the cron runner, but ensure emails sent use tenant-specific branding and links.

---

## 5. Recommended Implementation Sequence

To ensure zero downtime, data loss prevention, and seamless multi-tenancy activation, the following execution order is recommended:

```mermaid
graph TD
    A[Phase 1: DB Migration & Backfill] --> B[Phase 2: Middleware & Context]
    B --> C[Phase 3: Model Manager & Base Classes]
    C --> D[Phase 4: Views & Forms Scoping]
    D --> E[Phase 5: Public Portal & REST APIs]
    E --> F[Phase 6: Dashboard & Cron Jobs]
    F --> G[Phase 7: Verification & Testing]
```

### Phase 1: Database Schema Reconciliation & Data Backfill
1. Run pending Django migrations (`0018` through `0031` for `core`, `0004` through `0006` for `rental`) against the database.
2. Create a data migration to generate clean, unique `subdomain` values for all 8 existing `Company` records in `core_company`.
3. Copy existing `agent_id` values to `company_id` in `rental_rentalrenewal`.
4. Ensure `UserMaster` ID 1 (`admin@trimurtiestate.com`) is designated with proper tenant association or Superadmin flag.

### Phase 2: Core Middleware & Tenant Context Resolution
1. Verify `TenantMiddleware` in `core/middleware.py`.
2. Enhance tenant resolution logic:
   - Priority 1: Subdomain parsing (e.g. `tenant.localhost`, `tenant.trimurtiestate.com`).
   - Priority 2: Header `X-Tenant-ID` or Query parameter `tenant_id`.
   - Priority 3: Session `company_id` / `user_email`.
   - Priority 4: Superadmin tenant override selector.
3. Pass `request.tenant` into context processors so templates can display active company branding.

### Phase 3: Tenant-Aware Base Model & QuerySet Manager
1. Implement an abstract `TenantAwareModel` and `TenantManager` with default `.for_tenant(tenant)` filtering.
2. Inherit `TenantAwareModel` across `Property`, `AlphaData`, `DirectEnquiry`, `Campaign`, `DataSource`, `ImportTrack`, `RentalRenewal`, `RawData`, and `DashboardStats`.

### Phase 4: Application Views & Forms Tenant Scoping
1. Update view functions in `core/views.py`, `rental/views.py`, and `rawdata/views.py` to apply tenant filters to all QuerySets.
2. Auto-assign `request.tenant` in form saves and file upload handlers.
3. Restrict user assignment dropdowns to sales persons belonging to `request.tenant`.

### Phase 5: Public Portal & REST API Multi-Tenancy
1. Update `public_property_list` and `public_property_detail` to render tenant-specific inventory based on subdomain.
2. Refactor `DirectEnquirySerializer` in `core/serializers.py` to remove hardcoded user ID 8 and resolve tenant dynamically.

### Phase 6: Dashboard Metrics & Cron Jobs
1. Update `admin_dashboard` queries to calculate stats scoped to `request.tenant`.
2. Update `DashboardStats` table logic to store aggregated metrics per tenant company.

### Phase 7: Comprehensive Verification & End-to-End Audit
1. Run test suite to verify no cross-tenant data leaks occur.
2. Test login flows for Superadmin, Tenant Admin, and Sales Person.
3. Test subdomain resolution and public enquiry submissions.

---

## 6. Safety & Non-Interference Guarantee

- **No source code files were edited during this audit.**
- **No database migrations were executed.**
- **No data was altered.**

This report is submitted for user review and approval before proceeding with Phase 1 implementation.
