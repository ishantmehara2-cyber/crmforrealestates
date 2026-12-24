# Phase 1.7: Final Multi-Tenancy Migration Execution Plan & Reconciliation Report

**Project:** Trimurti Estates CRM & Portal (`TrimurtiEstatesForServer`)  
**Target Architecture:** Shared Database + Shared Schema with `company_id`-based Multi-Tenant Isolation  
**Phase:** Phase 1.7 – Final Business Decision Reconciliation & Phase 2 Preparation  
**Date:** February 2026  
**Status:** Planning Complete – Ready for User Review (No code changes, database writes, or migrations executed)

---

## Executive Summary & Non-Interference Confirmation

In strict compliance with Phase 1.7 safety rules:
- 🛑 **Zero source code modifications were executed.**
- 🛑 **Zero database migrations were run.**
- 🛑 **Zero database SQL updates, inserts, or deletes were performed.**
- 🛑 **Zero production data was altered.**

This report establishes the final, authoritative reconciliation of record counts, test data preservation design, tenant administrator onboarding strategy, and the exact step-by-step Phase 2 migration execution workflow.

---

## 1. Record Count Reconciliation (Phase 1.5 vs. Phase 1.6)

An exact mathematical audit was performed on `trimurtiestate.sql` to resolve why NULL counts differed between preliminary summaries and full row-by-row parses:

### Mathematical Proof of Database Snapshot Consistency

- **Database Snapshot:** The database dump `trimurtiestate.sql` was **identical and static** across all audit phases.
- **Root Cause of Discrepancy:**
  - Preliminary summaries calculated NULL counts by taking the highest primary key ID in the table and subtracting explicit assigned rows (e.g. Max ID 38 – 11 assigned = 27 NULLs for AlphaData).
  - The row-by-row parse in Phase 1.6 examined every physical row in the SQL dump, revealing deleted or skipped primary key IDs from legacy system operations.

### Authoritative Record Count Table

| Table Name | Physical Rows in SQL Dump | Explicit `company_id` SET | Explicit `company_id` NULL | Deleted / Skipped PK IDs in Sequence | Max Primary Key ID |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `core_alphadata` | **34 rows** | **11 rows** | **23 rows** | ID `3` | `35` |
| `core_directenquiry` | **37 rows** | **7 rows** | **30 rows** | IDs `13`, `14`, `15` | `40` |
| `rental_rentalrenewal` | **288 rows** | **0 rows** (`company_id` field pending migration) | **288 rows** | None | `288` |
| `core_company` | **51 rows** | Root Entities | N/A | None | `51` |
| `core_usermaster` | **8 rows** | **0 rows** (`company_id` field pending migration) | **8 rows** | None | `8` |
| `core_property` | **9 rows** | **9 rows** | **0 rows** | None | `9` |

---

## 2. Test Data Preservation Strategy

To satisfy the proposed business requirement (**preserve test data without exposing it in production lists**), the following design will be implemented:

### Technical Implementation Design
1. **Schema Extension:** Add `is_test = models.BooleanField(default=False, db_index=True, verbose_name="Is Test Record")` field to `AlphaData` and `DirectEnquiry`.
2. **Migration:** Compiled into a custom migration `core.0033_alphadata_is_test_and_more.py`.
3. **Backfill Flagging:** In the backfill script (`backfill_tenant_data.py`), test entries are flagged as `is_test = True`:
   - **AlphaData Test Record IDs:** `14`, `15`, `16`, `17`, `19`, `20`, `21`, `22`, `23`, `24`, `25`, `26`, `32`.
   - **DirectEnquiry Test Record IDs:** `9`, `11`, `12`, `17`, `18`, `19`, `20`, `21`, `22`, `23`, `24`, `32`, `33`, `34`, `35`, `36`, `37`.
4. **Application Scoping:**
   - Production QuerySets default to filtering out test records:  
     `AlphaData.objects.filter(company=request.tenant, is_test=False)`
   - Super Admin and Tenant Admin interfaces provide an optional query parameter `?show_test=true` to view and review test records for future cleanup.
5. **Data Integrity Guarantee:** Zero rows deleted, original primary key IDs and text preserved.

---

## 3. Tenant Administrator Onboarding Strategy

A secure provisioning workflow is established for Company 2 (`Lodha Developers`) and Company 4 (`Brijesh Kumar`):

### Provisioning Requirements & Rules

1. **Company 1 (Kolte-Patil Developers):** Retains User ID 3 (`sale@gibf.biz`, Associate Director) as Tenant Administrator (`company_id = 1`).
2. **Company 2 (Lodha Developers):** 
   - Status: Requires a new Tenant Admin user upon onboarding approval.
   - Provisioning Command: Executed on-demand:
     `python manage.py provision_tenant_admin --company-id 2 --email lodha.admin@lodhagroup.com --username "Lodha Admin"`
   - Password Security: Password hashed securely via Django's `make_password()` using Argon2/PBKDF2 SHA-256. No plain text stored.
   - Validation: Checks `UserMaster.objects.filter(Email=email).exists()` to prevent duplicate accounts.
3. **Company 3 (Trimurti Estates - Primary Brokerage):** Retains User ID 4 (`admin@gmail.com`, CEO) as Tenant Administrator (`company_id = 3`).
4. **Company 4 (Brijesh Kumar):** 
   - Status: **Dormant Shell.**
   - Subdomain: Reserved as `brijesh` but kept inactive (`IsActive = False`).
   - Activation Rule: Will NOT receive an admin user account until explicitly onboarded.
5. **System Accounts Protection (STRICT):**
   - **User ID 2 (`Thorve` - Super Admin):** `company_id = NULL`. Global platform administrator.
   - **User ID 8 (`api_user` - API Ingestion):** `company_id = NULL`. Global service user for API ingestion endpoints.

---

## 4. Final Subdomain Slug Assignment Table

| Company ID | Company Name | Sector | Proposed Subdomain Slug | Subdomain Status | Tenant Admin User |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Kolte-Patil Developers | Real Estate | `koltepatil` | Active | User 3 (`sale@gibf.biz`) |
| **2** | Lodha Developers | Real Estate | `lodha` | Pending Onboarding | Provision on Approval |
| **3** | Amit / Trimurti Estates | Real Estate | `trimurti` | Active | User 4 (`admin@gmail.com`) |
| **4** | Brijesh Kumar | None | `brijesh` | Reserved (Inactive) | None (Dormant) |
| **5–51** | Sourcing Agents (47 records) | Real Estate Agent | *[NO SUBDOMAIN]* | External Agents | None (Agent Contacts) |

---

## 5. Ordered Phase 2 Migration & Backfill Execution Plan

When Phase 2 execution is approved, commands will execute in this exact sequence:

```bash
# =========================================================
# STEP 1: Pre-Migration Safety & Database Backup
# =========================================================
mysqldump -u trimurti -p trimurtiestate > trimurtiestate_pre_phase2_backup.sql

# =========================================================
# STEP 2: Execute Unapplied Core Migrations (0018 through 0031)
# =========================================================
python manage.py migrate core 0018
python manage.py migrate core 0019
python manage.py migrate core 0020
python manage.py migrate core 0021
python manage.py migrate core 0022
python manage.py migrate core 0023
python manage.py migrate core 0024
python manage.py migrate core 0025  # Adds Company.subdomain, custom_domain, logo & UserMaster.company
python manage.py migrate core 0026
python manage.py migrate core 0027
python manage.py migrate core 0028
python manage.py migrate core 0029
python manage.py migrate core 0030
python manage.py migrate core 0031

# =========================================================
# STEP 3: Execute Unapplied Rental Migrations (0004 through 0006)
# =========================================================
python manage.py migrate rental 0004
python manage.py migrate rental 0005
python manage.py migrate rental 0006  # Adds RentalRenewal.company

# =========================================================
# STEP 4: Register and Migrate rawdata App
# =========================================================
# 1. Add 'rawdata' to INSTALLED_APPS in CRM/settings.py
# 2. Add company FK to rawdata/models.py (RawData & UtilityFileUpload)
python manage.py makemigrations rawdata
python manage.py migrate rawdata

# =========================================================
# STEP 5: Create & Execute Tenant Isolation & Test Data Migrations
# =========================================================
# Add company FK to core.Assignment and dashboard.DashboardStats
# Add is_test field to core.AlphaData and core.DirectEnquiry
python manage.py makemigrations core --name tenant_isolation_and_test_flag
python manage.py makemigrations dashboard --name dashboardstats_company_fk

python manage.py migrate core
python manage.py migrate dashboard

# =========================================================
# STEP 6: Execute Data Backfill Management Command
# =========================================================
python manage.py backfill_tenant_data
```

### Verification & Post-Migration Validation Checks
After Step 6, run post-migration validation script:
- Check 1: Verify `core_company` subdomains (`koltepatil`, `lodha`, `trimurti`).
- Check 2: Verify `core_usermaster.company_id` (Users 1, 4, 5, 6, 7 -> Company 3; User 3 -> Company 1; Users 2, 8 -> `NULL`).
- Check 3: Verify `rental_rentalrenewal.company_id` = 3 for all 288 rows while `agent_id` values (IDs 5–51) remain intact.
- Check 4: Verify `is_test = True` flags on test records in `AlphaData` and `DirectEnquiry`.

### Rollback Plan
If any step fails during execution:
1. Restore database dump: `mysql -u trimurti -p trimurtiestate < trimurtiestate_pre_phase2_backup.sql`
2. Revert Django migration state:
   - `python manage.py migrate core 0017`
   - `python manage.py migrate rental 0003`

---

## 6. Categorized Summary of Requirements & Approvals

### A. Verified Facts (Confirmed by Source Code & DB Dump)
- Database snapshot `trimurtiestate.sql` contains 34 physical `AlphaData` rows, 37 physical `DirectEnquiry` rows, 288 `RentalRenewal` rows, 51 `Company` rows, 8 `UserMaster` rows, and 9 `Property` rows.
- `Company` records 5–51 are Sourcing Agents created on `2026-07-17` (`CompanySector = 'Real Estate Agent'`).
- All 288 rental renewal agreements were imported on `2026-07-17` under the primary managing agency (Trimurti Estates).

### B. Proposed Business Decisions (Awaiting Human Approval)
1. **Subdomain Slugs:** `koltepatil` (Company 1), `lodha` (Company 2), `trimurti` (Company 3), `brijesh` (Company 4 - reserved/inactive).
2. **Test Data Preservation:** Retain test records with `is_test = True` and exclude from default production lists.
3. **Dormant Company 4:** Keep Company 4 dormant without creating an admin account during Phase 2.
4. **Rental Renewal Backfill:** Set `company_id = 3` across all 288 rental rows while preserving `agent_id` sourcing credit.

### C. Manual Approval Requirements Checklist
- [ ] Approve proposed subdomain slugs (`koltepatil`, `lodha`, `trimurti`).
- [ ] Approve `is_test` flagging strategy for test records.
- [ ] Approve Phase 2 migration and backfill execution sequence.

---

**Phase 1.7 Execution Plan Complete.** Standing by for explicit human approval to begin Phase 2.
