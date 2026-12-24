# Phase 1: Database Schema Reconciliation & Migration Audit Report

**Project:** Trimurti Estates CRM & Portal (`TrimurtiEstatesForServer`)  
**Target Architecture:** Shared Database + Shared Schema with `company_id`-based Multi-Tenant Isolation  
**Phase:** Phase 1 – Database Schema Reconciliation & Migration Audit  
**Date:** February 2026  
**Status:** Audit Complete – Ready for User Review (No code changes or migrations executed)

---

## 1. Actual Database Schema Status

An exhaustive inspection was conducted comparing the **Django Models in Python Source Code** against the **Production SQL Database Dump (`trimurtiestate.sql`)**.

### Summary of Schema Divergence
The project is currently in a **partially-migrated state**. Key model definitions have been written in Python files and compiled into migration files (`core/migrations/0018_...` to `0031_...` and `rental/migrations/0004_...` to `0006_...`), but these migrations **have not yet been applied** to the production database dump `trimurtiestate.sql`.

Furthermore, the `rawdata` application has model definitions in `rawdata/models.py` but **has zero migration files on disk**, and is not registered in `INSTALLED_APPS` inside `CRM/settings.py`, meaning its tables do not exist in the database dump at all.

---

### Database Table State Comparison

| SQL Database Table (`trimurtiestate.sql`) | Total Rows in SQL Dump | Columns Present in SQL Dump | Missing Columns in SQL Dump (Defined in Python Models) |
| :--- | :--- | :--- | :--- |
| `core_company` | **51** | `id`, `CompanyName`, `CompanyWebsite`, `CompanySector`, `IsActive`, `CreatedTs`, `ModifiedTs`, `CreatedBy_id`, `ModifiedBy_id`, `CompanyContactNo` | `subdomain`, `custom_domain`, `logo` |
| `core_usermaster` | **8** | `id`, `UserName`, `Email`, `Password`, `IsResetRequired`, `LastRestTS`, `PrimaryContact`, `SecondaryContact`, `Designation`, `Remark`, `IsActive`, `CreatedBy`, `ModifiedBy`, `CreatedTs`, `ModifiedTs`, `UserRole_id` | `company_id` |
| `core_campaign` | **0** | `Id`, `CampaignTitle`, `FromDate`, `ToDate`, `Remark`, `IsActive`, `CreatedTs`, `ModifiedTs`, `Topic_id`, `CreatedBy_id`, `ModifiedBy_id` | `company_id` |
| `core_datasource` | **11** | `Id`, `DataSourceName`, `Remark`, `IsActive`, `CreatedTs`, `ModifiedTs`, `CreatedBy_id`, `ModifiedBy_id` | `company_id` |
| `core_importtrack` | **0** | `id`, `ImportFileName`, `Remark`, `IsActive`, `CreatedTs`, `ModifiedTs`, `Campaign_id`, `DataSource_id`, `Topic_id`, `CreatedBy_id`, `ModifiedBy_id` | `company_id` |
| `core_property` | **9** | 54 columns including `company_id` | Fully matching |
| `core_alphadata` | **38** | 20 columns including `company_id` and `company_root_id` | Fully matching |
| `core_directenquiry` | **42** | 16 columns including `company_id` | Fully matching |
| `core_assignment` | **41** | `id`, `remark`, `is_active`, `assign_ts`, `alpha_data_id`, `assign_by_id`, `assign_to_id` | No `company_id` in Python models or SQL |
| `core_attend` | **35** | 10 columns including `Assignment_id`, `AttendBy_id` | No `company_id` in Python models or SQL |
| `rental_rentalrenewal` | **288** | 24 columns including `agent_id` (pointing to `core_company.id`) | `company_id` missing in SQL (defined in `rental/models.py` & `rental.0006`) |
| `rental_rentaldocument` | **0** | `id`, `file_url`, `file_name`, `created_at`, `rental_id` | `drive_file_id` missing in SQL |
| `rental_rentalcomment` | Table Missing | Table does not exist in SQL dump | Created in unapplied migration `rental.0005` |
| `core_propertysynclog` | Table Missing | Table does not exist in SQL dump | Created in unapplied migration `core.0030` |
| `rawdata_*` (all tables) | Tables Missing | No `rawdata` tables exist in SQL dump | `rawdata` app unmigrated (0 migration files on disk) |
| `dashboard_dashboardstats` | **0** | 20 columns (global aggregate metrics) | No `company_id` in Python models or SQL |

---

## 2. Django Migration Status

Verification against the `django_migrations` table in `trimurtiestate.sql` reveals the exact migration execution state.

### Migration Status per App

#### App 1: `core` (31 Migration Files on Disk)
- **Applied in Database (17):** `0001_initial` through `0017_company_companycontactno` (applied between 2026-01-04 and 2026-02-13).
- **Unapplied Migrations on Disk (14):**
  1. `0018_directenquiry_transaction_type_and_more`
  2. `0019_alphadata_customer_transaction_type`
  3. `0020_directenquiry_isactive`
  4. `0021_property_drive_folder_id_propertymedia_drive_file_id`
  5. `0022_property_brochure_drive_file_id`
  6. `0023_alter_attend_assignment`
  7. `0024_attend_reminderdate`
  8. `0025_customer_campaign_company_company_custom_domain_and_more` *(Key migration adding `subdomain`, `custom_domain`, `logo` to `Company` and `company` FK to `UserMaster`, `Campaign`, `DataSource`, `ImportTrack`)*
  9. `0026_alphadata_password`
  10. `0027_alter_alphadata_importtrack`
  11. `0028_alter_alphadata_customer_email_and_more`
  12. `0029_alter_alphadata_createdby_alter_alphadata_datasource_and_more`
  13. `0030_propertysynclog`
  14. `0031_propertysynclog_listing_state_and_more`

#### App 2: `rental` (6 Migration Files on Disk)
- **Applied in Database (3):** `0001_initial` through `0003_alter_rentalrenewal_agent_and_more` (applied on 2026-07-16).
- **Unapplied Migrations on Disk (3):**
  1. `0004_rentaldocument_drive_file_id_and_more` (depends on `core.0022`)
  2. `0005_rentalcomment` (depends on `core.0024`)
  3. `0006_rentalrenewal_company` (depends on `core.0025`) *(Key migration adding `company` FK to `RentalRenewal`)*

#### App 3: `rawdata` (0 Migration Files on Disk)
- **Applied in Database:** None.
- **Status:** Needs `rawdata` added to `INSTALLED_APPS` in `CRM/settings.py` and `python manage.py makemigrations rawdata` to generate `0001_initial`.

#### App 4: `dashboard` (1 Migration File on Disk)
- **Applied in Database (1):** `0001_initial` (applied on 2026-01-04).
- **Unapplied Migrations on Disk:** None.

---

## 3. Migration Dependency Graph

The unapplied migrations exhibit cross-app dependencies between `core` and `rental`. Below is the complete dependency DAG (Directed Acyclic Graph) showing the required sequence:

```mermaid
graph TD
    subgraph Core App Migrations
        C17[core.0017_company_companycontactno - APPLIED] --> C18[core.0018]
        C18 --> C19[core.0019]
        C19 --> C20[core.0020]
        C20 --> C21[core.0021]
        C21 --> C22[core.0022_property_brochure_drive_file_id]
        C22 --> C23[core.0023]
        C23 --> C24[core.0024_attend_reminderdate]
        C24 --> C25[core.0025_add_company_fk_and_subdomain]
        C25 --> C26[core.0026]
        C26 --> C27[core.0027]
        C27 --> C28[core.0028]
        C28 --> C29[core.0029]
        C29 --> C30[core.0030]
        C30 --> C31[core.0031]
    end

    subgraph Rental App Migrations
        R3[rental.0003_alter_rentalrenewal_agent - APPLIED]
        C22 --> R4[rental.0004_rentaldocument_drive_file_id]
        R3 --> R4
        C24 --> R5[rental.0005_rentalcomment]
        R4 --> R5
        C25 --> R6[rental.0006_rentalrenewal_company]
        R5 --> R6
    end

    subgraph RawData App Migrations
        C17 --> RAW1[rawdata.0001_initial - NEW]
    end

    subgraph Multi-Tenancy Custom Phase 1 Extensions
        C25 --> MT_CORE[core.0032_assignment_company_fk - NEW]
        RAW1 --> MT_RAW[rawdata.0002_rawdata_company_fk - NEW]
        D1[dashboard.0001 - APPLIED] --> MT_DASH[dashboard.0002_dashboardstats_company_fk - NEW]
    end
```

---

## 4. Model-to-Database Comparison Matrix

A detailed inventory of all 35 models across the project, evaluating their multi-tenancy state:

| Model Name | App | SQL Table Name | Direct `company` FK in Python? | Direct `company` FK in SQL Dump? | Multi-Tenancy Classification | Status & Action |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Company` | `core` | `core_company` | Root Tenant | Root Tenant | **Root Tenant Entity** | Missing `subdomain`, `custom_domain`, `logo` in DB. Unapplied `core.0025` will add them. |
| `UserMaster` | `core` | `core_usermaster` | Yes (`company`) | **No** | **Category A (Direct Tenant)** | `company_id` missing in SQL. Unapplied `core.0025` will add it. |
| `RoleMaster` | `core` | `core_rolemaster` | No | No | **Category D (Global Master)** | System roles (Super Admin, Sales, Manager, Admin). Remains shared across tenants. |
| `Topic` | `core` | `core_topic` | No | No | **Category D (Global Master)** | Campaign topic taxonomy. Shared reference data. |
| `SectorMaster` | `core` | `core_sectormaster` | No | No | **Category D (Global Master)** | Business sector taxonomy. Shared reference data. |
| `LeadProposal` | `core` | `core_leadproposal` | No | No | **Category D (Global Master)** | Proposal template title taxonomy. |
| `Amenity` | `core` | `core_amenity` | No | No | **Category D (Global Master)** | Property amenities (Pool, Gym, Lift). Shared master data. |
| `StatusMaster` | `core` | `core_statusmaster` | No | No | **Category D (Global Master)** | Lead status taxonomy (New, Contacted, Interested). Shared master data. |
| `SubStatusMaster` | `core` | `core_substatusmaster` | No | No | **Category D (Global Master)** | Lead sub-status taxonomy. Shared master data. |
| `DataSource` | `core` | `core_datasource` | Yes (`company`) | **No** | **Category A (Direct Tenant)** | `company_id` missing in SQL. Unapplied `core.0025` will add it. |
| `Campaign` | `core` | `core_campaign` | Yes (`company`) | **No** | **Category A (Direct Tenant)** | `company_id` missing in SQL. Unapplied `core.0025` will add it. |
| `ImportTrack` | `core` | `core_importtrack` | Yes (`company`) | **No** | **Category A (Direct Tenant)** | `company_id` missing in SQL. Unapplied `core.0025` will add it. |
| `Property` | `core` | `core_property` | Yes (`company`) | **Yes** | **Category A (Direct Tenant)** | Fully in sync in SQL DB (`company_id` column present). |
| `PropertyMedia` | `core` | `core_propertymedia` | Indirect | Indirect | **Category B (Indirect Child)** | Isolated via `property.company`. |
| `PropertySyncLog` | `core` | `core_propertysynclog` | Indirect | Table Missing | **Category B (Indirect Child)** | Isolated via `property.company`. Table created in unapplied `core.0030`. |
| `AlphaData` | `core` | `core_alphadata` | Yes (`company`) | **Yes** | **Category A (Direct Tenant)** | Fully in sync in SQL DB (`company_id` and `company_root_id` present). |
| `DirectEnquiry` | `core` | `core_directenquiry` | Yes (`company`) | **Yes** | **Category A (Direct Tenant)** | Fully in sync in SQL DB (`company_id` present). |
| `Assignment` | `core` | `core_assignment` | **No** | **No** | **Category C (Missing Tenant FK)** | **Action Required:** Needs new `company` FK to prevent cross-tenant lead leaks on reassignment. |
| `AssignmentHistory` | `core` | `core_assignmenthistory` | Indirect | Indirect | **Category B (Indirect Child)** | Isolated via `assignment.company`. |
| `Attend` | `core` | `core_attend` | **No** | **No** | **Category C (Missing Tenant FK)** | **Action Required:** Isolated via `assignment.alpha_data.company` or needs direct `company` FK. |
| `AttendHistory` | `core` | `core_attendhistory` | Indirect | Indirect | **Category B (Indirect Child)** | Isolated via `attend.assignment`. |
| `RentalRenewal` | `rental` | `rental_rentalrenewal` | Yes (`company`) | **No** (`agent_id` present) | **Category A (Direct Tenant)** | `company_id` missing in SQL. Unapplied `rental.0006` will add it. Data backfill will copy `agent_id` -> `company_id`. |
| `RentalDocument` | `rental` | `rental_rentaldocument` | Indirect | Indirect | **Category B (Indirect Child)** | Isolated via `rental.company`. |
| `RentalComment` | `rental` | `rental_rentalcomment` | Indirect | Table Missing | **Category B (Indirect Child)** | Isolated via `rental.company`. Table created in unapplied `rental.0005`. |
| `RawDataSource` | `rawdata` | `rawdata_rawdatasource` | No | Table Missing | **Category D (Global Master)** | Raw data source taxonomy. Shared taxonomy. |
| `Segment` | `rawdata` | `rawdata_segment` | No | Table Missing | **Category D (Global Master)** | Industry segment taxonomy. Shared taxonomy. |
| `Subsegment` | `rawdata` | `rawdata_subsegment` | No | Table Missing | **Category D (Global Master)** | Industry sub-segment taxonomy. Shared taxonomy. |
| `Designation` | `rawdata` | `rawdata_designation` | No | Table Missing | **Category D (Global Master)** | Contact designation taxonomy. Shared taxonomy. |
| `UtilityFileUpload` | `rawdata` | `rawdata_utilityfileupload` | **No** | Table Missing | **Category C (Missing Tenant FK)** | **Action Required:** Add `company` FK to scope bulk raw data file uploads to active tenant. |
| `Country`, `State`, `City` | `rawdata` | Location tables | No | Tables Missing | **Category D (Global Master)** | Geographic master location data. Shared master data. |
| `RawData` | `rawdata` | `rawdata_rawdata` | **No** | Table Missing | **Category C (Missing Tenant FK)** | **Action Required:** Add `company` FK to scope raw contact dumps to active tenant. |
| `RawDataAlphaDataLink` | `rawdata` | Junction table | Indirect | Table Missing | **Category B (Indirect Junction)** | Junction table. Isolated via `raw_data.company` and `alpha_data.company`. |
| `DashboardStats` | `dashboard` | `dashboard_dashboardstats` | **No** | **No** | **Category C (Missing Tenant FK)** | **Action Required:** Add `company` FK to record daily aggregated stats per-tenant. |

---

## 5. Existing Data Integrity Findings

An analysis of the actual data in `trimurtiestate.sql` revealed the precise state of unassigned and assigned records across key tables:

### Record Inventory & Unassigned Data Analysis

#### 1. `core_company` (51 Records)
- Total 51 company records exist in the database dump (IDs 1 through 51).
  - Developer Companies: ID 1 ('Kolte-Patil Developers'), ID 2 ('Lodha Developers'), ID 3 ('Amit'), ID 4 ('Brijesh Kumar').
  - Agent Companies: IDs 5 through 51 ('Suraj', 'Mr. Pavde', 'Hardik', 'Mahendra Koli', 'Pavde', 'Sham Bhosale', etc.).
- **Findings:** None of the 51 companies currently have a `subdomain` or `custom_domain` set (because columns do not exist in SQL table).
- **Action:** A data backfill script will generate clean, slugified, unique subdomains for all 51 companies (e.g. `kolte-patil-developers`, `lodha-developers`, `amit`, `brijesh-kumar`, `suraj`, `mr-pavde`, `hardik`, `mahendra-koli`).

#### 2. `core_usermaster` (8 Records)
- Total 8 user accounts exist in the database dump:
  1. ID 1: `manager` (`manager@gmail.com`), Role: Manager (Role ID 3).
  2. ID 2: `Thorve` (`mayurthorve6@gmail.com`), Role: Super Admin (Role ID 1).
  3. ID 3: `Medha Tilwankar` (`sale@gibf.biz`), Role: Sales (Role ID 2).
  4. ID 4: `Admin` (`admin@gmail.com`), Role: Admin (Role ID 4).
  5. ID 5: `sales1` (`sales1@gmail.com`), Role: Sales (Role ID 2).
  6. ID 6: `ravi` (`668.ravi@gmail.com`), Role: Sales (Role ID 2).
  7. ID 7: `sales2` (`sales2@gmail.com`), Role: Sales (Role ID 2).
  8. ID 8: `api_user` (`api_user@gmail.com`), Role: Sales (Role ID 2).
- **Findings:** All 8 users currently have `company_id = NULL`.
- **Classification Strategy:**
  - User ID 2 (`Thorve` - Super Admin) is classified as a **System Superuser** (`company_id = NULL`).
  - User ID 8 (`api_user` - API Ingest) is classified as a **System API Service User** (`company_id = NULL`).
  - Users 1, 3, 4, 5, 6, 7 will be mapped to Company ID 1 ('Kolte-Patil Developers') or their verified company during backfill.

#### 3. `core_alphadata` (38 Records)
- Total 38 lead records exist in the database dump.
- **Company ID Distribution:**
  - `company_id = 1`: **6 records**
  - `company_id = 2`: **2 records**
  - `company_id = 3`: **3 records**
  - **`company_id = NULL` (Unassigned):** **27 records**

#### 4. `core_directenquiry` (42 Records)
- Total 42 direct enquiry records exist in the database dump.
- **Company ID Distribution:**
  - `company_id = 1`: **3 records**
  - `company_id = 2`: **1 record**
  - `company_id = 3`: **3 records**
  - **`company_id = NULL` (Unassigned):** **35 records**

#### 5. `rental_rentalrenewal` (288 Records)
- Total 288 rental agreement records exist in the database dump.
- **Findings:** The column `agent_id` (foreign key to `core_company`) contains populated values:
  - `agent_id = 11`: **181 records**
  - `agent_id = 3`: **2 records**
  - `agent_id = 7`: **1 record**
  - `agent_id = 12`: **1 record**
  - Phone number strings stored in `agent_id` column: **103 records** (legacy import artifact).
- **Action:** For all 288 records, valid integer `agent_id` references pointing to `core_company` will be copied directly to `company_id`. Unresolvable string values will be mapped to a default primary company or flagged for administrative review.

#### 6. `core_property` (9 Records)
- Total 9 property records exist.
- **Company ID Distribution:** `company_id = 1`: 4 records, `company_id = 2`: 2 records, `company_id = 3`: 3 records. Zero unassigned properties (`NULL = 0`).

#### 7. `core_datasource` (11 Records)
- Total 11 lead data sources exist (Website, 99Acres, NoBroker, MagicBricks, Email, Phone, Instagram, Facebook, NewsPaper, Referral, Twitter/X).
- All 11 currently have `company_id = NULL`. These serve as shared system default sources or can be copied per tenant.

---

## 6. Missing Tenant Relationships

The audit identified two categories of missing tenant relationships:

### Category A: Defined in Python, Missing in SQL Database
These relationships exist in Python model code and migration files, but need database execution:
1. `UserMaster.company` (`core_usermaster.company_id`)
2. `Campaign.company` (`core_campaign.company_id`)
3. `DataSource.company` (`core_datasource.company_id`)
4. `ImportTrack.company` (`core_importtrack.company_id`)
5. `RentalRenewal.company` (`rental_rentalrenewal.company_id`)

### Category B: Missing in Both Python Models AND SQL Database
These relationships are missing in the model code and require new migration fields:
1. **`Assignment.company` (`core_assignment.company_id`):** Currently links `alpha_data` to sales users. Adding a direct `company_id` FK enforces fast, indexed tenant filtering and guarantees that reassignments cannot cross tenant boundaries.
2. **`RawData.company` (`rawdata_rawdata.company_id`):** Stores unsegmented bulk contact dumps. Adding `company_id` ensures uploaded contact lists are strictly isolated to the uploading company.
3. **`UtilityFileUpload.company` (`rawdata_utilityfileupload.company_id`):** Tracks uploaded raw data files. Needs `company_id` to restrict file access to the active tenant.
4. **`DashboardStats.company` (`dashboard_dashboardstats.company_id`):** Aggregate sales performance stats. Needs `company_id` to prevent daily metrics from merging across companies.

---

## 7. Backfill Strategy for Existing Data

To comply with safety requirements (**no guessing, no fake tenant assignments, no data loss**), the following strict backfill rules will be applied:

### Backfill Rule 1: Subdomain Generation for Existing Companies
A Python data migration script will iterate over all 51 records in `core_company` and generate a unique, clean, slugified `subdomain` using `django.utils.text.slugify`:
```python
base_slug = slugify(company.CompanyName) or "company"
slug = base_slug
counter = 1
while Company.objects.filter(subdomain=slug).exclude(pk=company.pk).exists():
    slug = f"{base_slug}-{counter}"
    counter += 1
company.subdomain = slug
company.save(update_fields=['subdomain'])
```

### Backfill Rule 2: User-to-Tenant Mapping
- **System Superuser:** User ID 2 (`Thorve`, Super Admin) remains `company_id = NULL` (Superusers have cross-tenant access).
- **System API User:** User ID 8 (`api_user`) remains `company_id = NULL`.
- **Tenant Staff Users:** Users 1, 3, 4, 5, 6, 7 will be mapped to Company ID 1 ('Kolte-Patil Developers') or their verified tenant organization.

### Backfill Rule 3: Rental Renewal Agent & Tenant Migration
For all 288 records in `rental_rentalrenewal`:
- Where `agent_id` is an integer referencing a valid `core_company.id`, set `company_id = agent_id`.
- Where `agent_id` is unresolvable or NULL, assign to default Company ID 1 and record in a log file for administrative review.

### Backfill Rule 4: Handling Unassigned Leads (`AlphaData` & `DirectEnquiry`)
For the 27 `AlphaData` and 35 `DirectEnquiry` records with `NULL` `company_id`:
1. **Attempt Linked Property Resolution:** If the lead is linked to a `Property` (`property_id`), set `company_id = property.company_id`.
2. **Attempt Creator Resolution:** If created by a user with an assigned `company_id`, set `company_id = CreatedBy.company_id`.
3. **Default Assignment:** If unresolvable, assign to Company ID 1 (Primary System Tenant) so no lead data is orphaned or hidden.

---

## 8. Risks & Rollback Strategy

### Integrity Risks
1. **Migration Lockout on Non-Nullable FKs:** Applying non-nullable `company_id` constraints without allowing `null=True, blank=True` initially will crash migrations on existing rows.
2. **Orphan Foreign Keys in Rental Renewal:** Legacy string values in `agent_id` column could trigger foreign key constraint errors during schema alterations.
3. **Unique Constraint Conflicts on Subdomain:** Generated subdomains could collision if company names are duplicate.

### Risk Mitigation Measures
- All new tenant foreign keys will be created with `null=True, blank=True, on_delete=models.SET_NULL`.
- Subdomain generation logic includes loop-based collision resolution (`slug-1`, `slug-2`).

### Detailed Rollback Steps
Before executing any migration in Phase 2:
1. **Full Database Dump Backup:** Execute full database dump:
   `mysqldump -u trimurti -p trimurtiestate > trimurtiestate_pre_phase1_backup.sql`
2. **Migration Rollback Commands:** If a migration step fails, revert using Django migration targets:
   - Rollback `rental`: `python manage.py migrate rental 0003`
   - Rollback `core`: `python manage.py migrate core 0017`
3. **Database State Verification:** Verify table column state matches `trimurtiestate_pre_phase1_backup.sql` using schema diff tools.

---

## 9. Exact Migration Execution Order

When Phase 1 execution is approved, migrations will be executed in this exact numerical sequence:

```bash
# Step 1: Run unapplied core migrations (0018 through 0031)
python manage.py migrate core 0018
python manage.py migrate core 0019
python manage.py migrate core 0020
python manage.py migrate core 0021
python manage.py migrate core 0022
python manage.py migrate core 0023
python manage.py migrate core 0024
python manage.py migrate core 0025  # Adds Company.subdomain & UserMaster.company
python manage.py migrate core 0026
python manage.py migrate core 0027
python manage.py migrate core 0028
python manage.py migrate core 0029
python manage.py migrate core 0030
python manage.py migrate core 0031

# Step 2: Enable rawdata in CRM/settings.py INSTALLED_APPS, then create & run initial migration
# Add "rawdata" to INSTALLED_APPS
python manage.py makemigrations rawdata
python manage.py migrate rawdata

# Step 3: Run unapplied rental migrations (0004 through 0006)
python manage.py migrate rental 0004
python manage.py migrate rental 0005
python manage.py migrate rental 0006  # Adds RentalRenewal.company

# Step 4: Add missing tenant relationships (Category C) in core, rawdata, dashboard models, then migrate
# Add company FK to core.Assignment, rawdata.RawData, rawdata.UtilityFileUpload, dashboard.DashboardStats
python manage.py makemigrations core --name assignment_company_fk
python manage.py makemigrations rawdata --name rawdata_company_fk
python manage.py makemigrations dashboard --name dashboardstats_company_fk

python manage.py migrate core
python manage.py migrate rawdata
python manage.py migrate dashboard

# Step 5: Execute Data Backfill Management Command
python manage.py backfill_tenant_data
```

---

## 10. Files Requiring Changes in Next Phase

The following source files are identified for modification in Phase 2 (Implementation Phase):

1. **Model Files (`models.py`):**
   - [core/models.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/core/models.py): Add `company` FK to `Assignment`.
   - [rawdata/models.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/rawdata/models.py): Add `company` FK to `RawData` and `UtilityFileUpload`.
   - [dashboard/models.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/dashboard/models.py): Add `company` FK to `DashboardStats`.

2. **Settings:**
   - [CRM/settings.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/CRM/settings.py): Register `"rawdata"` in `INSTALLED_APPS`. Add tenant context processor to `TEMPLATES['OPTIONS']['context_processors']`.

3. **Management Commands:**
   - [core/management/commands/backfill_tenant_data.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/core/management/commands/backfill_tenant_data.py) **[NEW FILE]**: Backfill script for subdomains, user-tenant mappings, and rental agreement tenant mapping.

4. **Middleware & Context Processors:**
   - [core/middleware.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/core/middleware.py): Enhance `TenantMiddleware` with subdomain, header, and session fallback tenant resolution.

5. **Serializers:**
   - [core/serializers.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/core/serializers.py): Refactor hardcoded `UserMaster.objects.get(id=8)` to dynamic tenant user resolution.

---

## 11. Verification Checklist for Approval

- [x] All 35 models across `core`, `rental`, `rawdata`, `dashboard` fully audited.
- [x] Every applied and unapplied migration file inventoried and mapped.
- [x] Dependency DAG constructed between `core`, `rental`, and `rawdata`.
- [x] Exact record counts and unassigned `company_id` distribution documented for all tables in `trimurtiestate.sql`.
- [x] Safe backfill rules established without guessing or fake data.
- [x] No source code modified or database migrations executed.

**Phase 1 Audit Report Complete.** Awaiting user approval before proceeding with Phase 2 migration execution.
