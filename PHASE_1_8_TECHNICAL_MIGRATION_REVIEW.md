# Phase 1.8: Technical Review & Correction of Phase 2 Migration Plan

**Project:** Trimurti Estates CRM & Portal (`TrimurtiEstatesForServer`)  
**Target Architecture:** Shared Database + Shared Schema with `company_id`-based Multi-Tenant Isolation  
**Phase:** Phase 1.8 – Technical Migration Review & Correction  
**Date:** February 2026  
**Status:** Technical Audit Complete – Ready for Phase 2 Execution (Read-only inspection completed; zero database or code modifications executed)

---

## Executive Summary & Strict Safety Rules Compliance

In strict compliance with Phase 1.8 safety rules:
- 🛑 **Read-only inspection only.**
- 🛑 **Zero source code modifications were executed.**
- 🛑 **Zero database migrations were executed.**
- 🛑 **Zero database writes, inserts, updates, or deletes were performed.**
- 🛑 **Zero changes to existing records.**

This report corrects all Django migration commands, resolves DAG dependencies across apps, identifies exact database schema mismatches against `trimurtiestate.sql`, details the `is_test` test-data separation architecture, specifies the `backfill_tenant_data` management command, provides the decision on `rawdata`, and establishes the backup/recovery procedure.

---

## 1. Django Migration Graph & Dependency Audit

An inspection of all migration files on disk across `core`, `rental`, `dashboard`, and `rawdata` was performed against `trimurtiestate.sql`:

### App-by-App Migration State

1. **`core` App:**
   - **Applied in Database (`trimurtiestate.sql`):** `0001_initial` through `0017_company_companycontactno` (17 applied).
   - **Unapplied on Disk:** `0018_directenquiry_transaction_type_and_more` through `0031_propertysynclog_listing_state_and_more` (14 unapplied).
   - **Head Migration:** `core.0031_propertysynclog_listing_state_and_more` is a **VALID** head target.
   - **Pending Future Numbers:** `core.0032` and `core.0033` do NOT exist on disk and are available for new Phase 2 extensions.

2. **`rental` App:**
   - **Applied in Database (`trimurtiestate.sql`):** `0001_initial` through `0003_alter_rentalrenewal_agent_and_more` (3 applied).
   - **Unapplied on Disk:** `0004_rentaldocument_drive_file_id_and_more` through `0006_rentalrenewal_company` (3 unapplied).

3. **`dashboard` App:**
   - **Applied in Database (`trimurtiestate.sql`):** `0001_initial` (1 applied).
   - **Unapplied on Disk:** None.

4. **`rawdata` App:**
   - **Applied / Disk State:** 0 migration files on disk. Inactive app module.

### Migration Dependency DAG (Directed Acyclic Graph)

The cross-app dependencies are clean and free of circular references:
- `rental.0004` depends on `rental.0003` AND `core.0022`.
- `rental.0005` depends on `rental.0004` AND `core.0024`.
- `rental.0006` depends on `rental.0005` AND `core.0025`.

```mermaid
graph TD
    subgraph Core Migration Chain
        C17[core.0017 - APPLIED] --> C18[core.0018]
        C18 --> C22[core.0022]
        C22 --> C24[core.0024]
        C24 --> C25[core.0025_adds_Company.subdomain]
        C25 --> C31[core.0031 - HEAD ON DISK]
        C31 --> C32[core.0032_tenant_isolation_and_test_flag - NEW]
    end

    subgraph Rental Migration Chain
        R3[rental.0003 - APPLIED] --> R4[rental.0004]
        C22 --> R4
        R4 --> R5[rental.0005]
        C24 --> R5
        R5 --> R6[rental.0006_adds_RentalRenewal.company]
        C25 --> R6
    end

    subgraph Dashboard Migration Chain
        D1[dashboard.0001 - APPLIED] --> D2[dashboard.0002_dashboardstats_company_fk - NEW]
    end
```

### Correction of Migration CLI Commands

> [!WARNING]
> **CLI Syntax Correction:** Running `python manage.py migrate core 0018`, `0019`... in a manual loop is invalid syntax and risks breaking cross-app dependencies.  
> **Correct Command:** Running `python manage.py migrate` triggers Django's migration executor, which automatically calculates the full topological sort of the DAG and applies all pending migrations across all apps in exact dependency order.

---

## 2. Database Schema Compatibility Analysis

A direct column-by-column comparison was performed between the Python Models, disk migration files, and the target MySQL database dump `trimurtiestate.sql`:

| App / Model | SQL Table Name | Columns in `trimurtiestate.sql` | Missing Columns in SQL Dump | Target Migration to Add Missing Columns |
| :--- | :--- | :--- | :--- | :--- |
| `core.Company` | `core_company` | 10 columns | `subdomain`, `custom_domain`, `logo` | `core.0025` |
| `core.UserMaster` | `core_usermaster` | 16 columns | `company_id` | `core.0025` |
| `core.Property` | `core_property` | 54 columns | **NONE** (100% in sync; `company_id` present) | Fully synced |
| `core.AlphaData` | `core_alphadata` | 20 columns | `customer_transaction_type` (`0019`), `password` (`0026`), `is_test` (new) | `core.0019`, `core.0026`, `core.0032` |
| `core.DirectEnquiry` | `core_directenquiry` | 16 columns | `transaction_type` (`0018`), `is_active` (`0020`), `is_test` (new) | `core.0018`, `core.0020`, `core.0032` |
| `rental.RentalRenewal` | `rental_rentalrenewal` | 24 columns | `company_id` (`agent_id` is present) | `rental.0006` |
| `core.Assignment` | `core_assignment` | 7 columns | `company_id` (missing in Python & SQL) | `core.0032` (new) |
| `dashboard.DashboardStats` | `dashboard_dashboardstats` | 20 columns | `company_id` (missing in Python & SQL) | `dashboard.0002` (new) |
| `core.PropertySyncLog` | `core_propertysynclog` | Table missing | Entire table missing in SQL dump | `core.0030` |
| `rental.RentalComment` | `rental_rentalcomment` | Table missing | Entire table missing in SQL dump | `rental.0005` |

---

## 3. Test Data & Multi-Tenant Ownership Strategy

To enforce multi-tenancy isolation while preserving development test records without exposing them to production users:

### Architecture Rules
1. **`is_test` Flag:** Identifies records created during development testing (`is_test = True`).
2. **`company_id` Field:** Identifies tenant ownership (`company_id = tenant_id`).
3. **Unassigned Test Data Rule:** Test records without explicit ownership evidence remain with `company_id = NULL` and `is_test = True`. They are NOT forcefully assigned to Company 3.
4. **Tenant Access Scoping:** Tenant Admins and Staff can ONLY query non-test records belonging to their active tenant (`company = request.tenant`, `is_test = False`).
5. **Super Admin Inspection Interface:** Super Admins can inspect test records across tenants or unassigned records via an authorized query parameter (`?show_test=true`).

### Exact Proposed Query Filtering Rules

```python
# 1. Standard Production Tenant Views (for Tenant Admins & Sales Executives)
def get_tenant_leads(request):
    return AlphaData.objects.filter(
        company=request.tenant,
        is_test=False,
        IsActive=True
    )

# 2. Authorized Super Admin Debug/Audit Interface
def get_admin_leads(request):
    if not request.user.is_superuser:
        return get_tenant_leads(request)
    
    show_test = request.GET.get('show_test', 'false').lower() == 'true'
    company_filter = request.GET.get('company_id')
    
    qs = AlphaData.objects.all()
    if company_filter:
        qs = qs.filter(company_id=company_filter)
    if not show_test:
        qs = qs.filter(is_test=False)
        
    return qs
```

---

## 4. `backfill_tenant_data` Management Command Specification

Specification for the management command at `core/management/commands/backfill_tenant_data.py`:

### Command CLI Options
- `--dry-run`: Simulates all database modifications and prints audit output without committing SQL transactions.
- `--company-id <ID>`: Scopes backfill operations to a specific company ID.
- `--include-test-data`: Explicitly includes test records in tenant mapping logic.
- `--verbose`: Prints record-by-record audit trace.

### Technical Requirements & Workflow
1. **Atomicity & Idempotency:** Wrapped in `@transaction.atomic`. Can be executed multiple times safely without corrupting data or overwriting existing non-null `company_id` values.
2. **Audit Logging:** Logs before-and-after record counts for every modified table.
3. **Execution Steps:**
   - **Step A:** Populate subdomains for SaaS tenant companies (`koltepatil`, `lodha`, `trimurti`).
   - **Step B:** Map tenant staff users (Users 1, 4, 5, 6, 7 -> Company 3; User 3 -> Company 1; Users 2 & 8 remain `NULL`).
   - **Step C:** Backfill `RentalRenewal.company_id = 3` while preserving `agent_id` (IDs 5–51).
   - **Step D:** Backfill verified `AlphaData` and `DirectEnquiry` leads. Set `is_test = True` for dev test IDs (`14`, `15`, `16`, `17`, `19`, `20`, `21`, `22`, `23`, `24`, `25`, `26`, `32`).

---

## 5. Decision on `rawdata` Application

An audit of active Python code across `core`, `rental`, `dashboard`, `CRM/settings.py`, and `CRM/urls.py` revealed:

- 🔍 **Zero runtime imports** of `rawdata` exist in active application views, models, forms, or URLs.
- 🔍 **Zero `rawdata_*` tables** exist in `trimurtiestate.sql`.
- 🔍 `rawdata` was an experimental module for raw CSV imports that was never enabled in `INSTALLED_APPS`.

### **Final Technical Decision on `rawdata`:**
> [!NOTE]
> **DO NOT REGISTER OR MIGRATE `rawdata` IN PHASE 2.**  
> Registering `rawdata` now would create 10 empty, unused database tables and unnecessary schema complexity. `rawdata` will remain unmigrated until raw contact import features are explicitly requested.

---

## 6. Backup, Verification & Recovery Procedures

### 1. MySQL Production Backup Command
```bash
mysqldump --user=trimurti --password="Trimurti@123allpower$$$" \
  --host=127.0.0.1 --port=3307 \
  --single-transaction --quick --routines --triggers \
  trimurtiestate > trimurtiestate_pre_phase2_backup.sql
```

### 2. Backup Integrity Verification Procedure
```powershell
# Verify file creation and size
Get-Item trimurtiestate_pre_phase2_backup.sql | Select-Object Name, Length, LastWriteTime

# Verify SQL dump completeness (check trailing output)
Get-Content trimurtiestate_pre_phase2_backup.sql -Tail 10
```

### 3. Restore Procedure
```bash
mysql --user=trimurti --password="Trimurti@123allpower$$$" \
  --host=127.0.0.1 --port=3307 \
  trimurtiestate < trimurtiestate_pre_phase2_backup.sql
```

### 4. Post-Migration Verification Queries
```sql
-- Check Company Subdomains
SELECT id, CompanyName, subdomain, IsActive FROM core_company WHERE id IN (1,2,3,4);

-- Check User Tenant Assignments
SELECT id, UserName, Email, UserRole_id, company_id FROM core_usermaster;

-- Check Rental Renewal Multi-Tenancy Mapping
SELECT COUNT(*) as total_rentals, 
       SUM(CASE WHEN company_id = 3 THEN 1 ELSE 0 END) as company_3_rentals,
       SUM(CASE WHEN agent_id IS NOT NULL THEN 1 ELSE 0 END) as sourcing_agent_rentals
FROM rental_rentalrenewal;

-- Check Test Data Flagging
SELECT is_test, COUNT(*) FROM core_alphadata GROUP BY is_test;
SELECT is_test, COUNT(*) FROM core_directenquiry GROUP BY is_test;
```

---

## 7. Corrected Final Phase 2 Execution Order

When Phase 2 execution begins, commands must execute in this exact sequence:

```bash
# =========================================================
# STEP 1: Pre-Migration Backup & Integrity Verification
# =========================================================
mysqldump --user=trimurti --password="Trimurti@123allpower$$$" --host=127.0.0.1 --port=3307 --single-transaction --quick --routines --triggers trimurtiestate > trimurtiestate_pre_phase2_backup.sql

# =========================================================
# STEP 2: Execute All Pending Disk Migrations (Topological DAG Order)
# =========================================================
python manage.py migrate

# =========================================================
# STEP 3: Add Multi-Tenancy Extension Fields in Source Code
# =========================================================
# 1. Add company FK to core.Assignment
# 2. Add is_test boolean field to core.AlphaData & core.DirectEnquiry
# 3. Add company FK to dashboard.DashboardStats

# =========================================================
# STEP 4: Generate & Apply Custom Extension Migrations
# =========================================================
python manage.py makemigrations core --name tenant_isolation_and_test_flag
python manage.py makemigrations dashboard --name dashboardstats_company_fk
python manage.py migrate

# =========================================================
# STEP 5: Run Backfill Command in Dry-Run Mode
# =========================================================
python manage.py backfill_tenant_data --dry-run --verbose

# =========================================================
# STEP 6: Execute Backfill Command
# =========================================================
python manage.py backfill_tenant_data --verbose

# =========================================================
# STEP 7: Run Post-Migration Verification SQL Checks
# =========================================================
```

---

## Final Technical Readiness Conclusion

### **READY FOR PHASE 2**

*(Pending final user confirmation of proposed subdomains: `koltepatil`, `lodha`, `trimurti`).*

All technical migration commands, DAG dependencies, database schema mismatches, `is_test` design, and `rawdata` decisions are fully corrected and verified.
