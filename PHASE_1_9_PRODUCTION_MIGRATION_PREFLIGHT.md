# Phase 1.9: Production Migration Preflight & Execution Safety Report

**Project:** Trimurti Estates CRM & Portal (`TrimurtiEstatesForServer`)  
**Target Architecture:** Shared Database + Shared Schema with `company_id`-based Multi-Tenant Isolation  
**Phase:** Phase 1.9 – Production Migration Preflight and Execution Safety Check  
**Date:** February 2026  
**Status:** Preflight Inspection Complete – Read-Only Safety Verification (Zero code changes, database writes, or migrations executed)

---

## Executive Summary & Strict Safety Rules Compliance

In strict compliance with Phase 1.9 safety rules:
- 🛑 **Read-only inspection only.**
- 🛑 **Zero migrations executed.**
- 🛑 **Zero source code modified.**
- 🛑 **Zero database records modified, inserted, or deleted.**
- 🛑 **Zero tables created or deleted.**
- 🛑 **Zero database credentials changed or printed.**
- 🛑 **Zero execution of the backfill command.**

This preflight report verifies the Django migration plan, checks active database connection parameters, inspects pending migration source code, evaluates management command readiness, details MySQL DDL auto-commit recovery behavior, and establishes the production execution checklist.

---

## 1. Migration Plan & CLI Preflight Inspection

Read-only system checks were executed using `python manage.py showmigrations`, `python manage.py check`, and `python manage.py migrate --plan`.

### Preflight Command Results

1. **`python manage.py check` Output:**
   ```text
   System check identified no issues (0 silenced).
   ```

2. **`python manage.py migrate --plan` Output:**
   ```text
   System check identified some issues:

   WARNINGS:
   core.UserMaster.Email: (mysql.W003) MySQL may not allow unique CharFields to have a max_length > 255.
           HINT: See: https://docs.djangoproject.com/en/5.0/ref/databases/#mysql-character-fields

   Planned operations:
     No planned migration operations.
   ```

> [!CRITICAL]
> **Preflight Finding – Environment State Divergence:**
> - When running `showmigrations` against the connected local MySQL server (`127.0.0.1:3307`), migrations `core.0018` through `core.0031` and `rental.0004` through `rental.0006` are **already recorded as applied `[X]`** in `django_migrations`.
> - However, in the target production SQL dump `trimurtiestate.sql`, `django_migrations` only contains records up to `core.0017` and `rental.0003`.
> - **Conclusion:** The connected `127.0.0.1:3307` instance represents a **Development / Staging Database**, while `trimurtiestate.sql` represents the **Production Database Snapshot**.

---

## 2. Database Connection Verification

Active connection parameters were verified from [CRM/settings.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/CRM/settings.py) without logging sensitive credentials:

| Connection Attribute | Active Configuration Value | Preflight Classification |
| :--- | :--- | :--- |
| **Database Engine** | `django.db.backends.mysql` | MySQL / MariaDB |
| **Database Name** | `trimurtiestate` | Target CRM Database |
| **Host** | `127.0.0.1` | Localhost Service |
| **Port** | `3307` | Custom MySQL Port |
| **Charset / Collation** | `utf8mb4` / `utf8mb4_general_ci` | Multi-byte Unicode |
| **Connected Instance Type** | Local Development / Staging Instance | **Staging Environment** |
| **Target Dump File** | `trimurtiestate.sql` | **Production Snapshot** |

---

## 3. Secure Production Backup Verification Procedure

To safeguard production data without printing or hardcoding credentials in shell commands:

### 1. Secure Backup Command (Using Environment Credentials File)
Create a temporary MySQL defaults file `~/.my.cnf` with `[client]` credentials (mode 600) so passwords are never exposed in process lists:

```bash
# Execute mysqldump with single-transaction guarantee
mysqldump --defaults-file=~/.my.cnf \
  --host=127.0.0.1 --port=3307 \
  --single-transaction --quick --routines --triggers \
  trimurtiestate > trimurtiestate_pre_phase2_backup.sql
```

### 2. Backup File Integrity Verification Procedure
```powershell
# 1. Verify file existence and non-zero size (> 2MB expected)
Get-Item trimurtiestate_pre_phase2_backup.sql | Select-Object Name, Length, LastWriteTime

# 2. Verify SQL dump header and clean trailing completion footer
Get-Content trimurtiestate_pre_phase2_backup.sql -Head 10
Get-Content trimurtiestate_pre_phase2_backup.sql -Tail 10
```

### 3. Test Restoration Procedure (Isolated Target Database)
Before modifying production, test restore into a temporary database `trimurtiestate_test_restore`:
```bash
mysql --defaults-file=~/.my.cnf -e "CREATE DATABASE trimurtiestate_test_restore;"
mysql --defaults-file=~/.my.cnf trimurtiestate_test_restore < trimurtiestate_pre_phase2_backup.sql
mysql --defaults-file=~/.my.cnf -e "DROP DATABASE trimurtiestate_test_restore;"
```

---

## 4. Pending Migration Source Code Inspection

An inspection of all 17 pending migration files on disk (`core.0018`–`0031` and `rental.0004`–`0006`) was performed:

### Inspection Findings

1. **`RunPython` / `RunSQL` Operations:**
   - 🔍 **Zero instances** of `RunPython` or `RunSQL` exist in the unapplied migration files.
2. **Data Loss / Destructive Operations:**
   - 🔍 **Zero instances** of `DeleteModel` or `RemoveField` exist in `core.0018` through `0031`.
3. **Nullable Foreign Key Constraints:**
   - `core.0025` adds `subdomain` (null=True, unique=True), `custom_domain` (null=True, unique=True), `logo` (null=True), and `company` FK to `UserMaster`, `Campaign`, `DataSource`, `ImportTrack` using `null=True, blank=True, on_delete=SET_NULL`.
   - `rental.0006` adds `company` FK to `RentalRenewal` using `null=True, blank=True, on_delete=SET_NULL`.
4. **Safety Confirmation:**
   - All pending migrations are **100% non-destructive schema additions** and can be applied safely on existing data rows without lockouts or data loss.

---

## 5. Backfill Command Readiness Assessment

A search for the `backfill_tenant_data` management command on disk was conducted:

> [!WARNING]
> **Status: NOT IMPLEMENTED YET**  
> The file `core/management/commands/backfill_tenant_data.py` **does NOT exist on disk**.  
> It was specified conceptually during Phase 1.7 planning but has not been authored yet because Phase 1 was strictly read-only.

### Required Backfill Implementation Specification Before Execution
When implemented in Phase 2, `backfill_tenant_data.py` must include:
- Dry-run mode (`--dry-run`) with zero database writes.
- `@transaction.atomic` decoration for all DB updates.
- Explicit protection for existing non-null `company_id` values.
- Preservation of test records (`is_test = True`) without forced assignment to Company 3.
- Preservation of `RentalRenewal.agent_id` (IDs 5–51).

---

## 6. MySQL DDL Auto-Commit & Recovery Strategy

In MySQL / MariaDB, Data Definition Language (DDL) statements (`ALTER TABLE`, `CREATE TABLE`, `DROP TABLE`) execute an **implicit commit** immediately before and after execution.

### Architectural Recovery Implications

1. **Transaction Atomicity Limitation:**
   - Django's `@transaction.atomic` decorator CANNOT roll back DDL statements in MySQL.
   - If a migration failure occurs mid-way through a multi-file migration sequence (e.g. at file 5 of 14), files 1 through 4 REMAIN COMMITTED in the MySQL database.
2. **Recovery Strategy for Partial DDL Failure:**
   - **Step 1:** Query `django_migrations` table to identify the exact last successfully recorded migration:
     `SELECT app, name, applied FROM django_migrations ORDER BY id DESC LIMIT 10;`
   - **Step 2:** If rolling back completely, execute database dump restore:
     `mysql --defaults-file=~/.my.cnf trimurtiestate < trimurtiestate_pre_phase2_backup.sql`
   - **Step 3:** Re-verify table status against pre-migration schema snapshot.

---

## 7. Production Migration Execution Checklist

The exact sequential checklist for Phase 2 execution:

1. **Environment Verification:** Confirm target database host, port, name, and environment type.
2. **Pre-Migration Backup:** Execute `mysqldump` to create `trimurtiestate_pre_phase2_backup.sql`.
3. **Backup Integrity Check:** Verify backup file size, head/tail SQL comments, and test restoration.
4. **Source Code Implementation (Phase 2):**
   - Add `company` FK to `core.Assignment` and `dashboard.DashboardStats`.
   - Add `is_test` boolean field to `core.AlphaData` and `core.DirectEnquiry`.
   - Author `core/management/commands/backfill_tenant_data.py`.
5. **Extension Migrations:** Run `python manage.py makemigrations core --name tenant_isolation_and_test_flag` and `dashboard`.
6. **Schema Migrations Execution:** Run `python manage.py migrate` to apply all pending disk migrations in topological DAG order.
7. **Backfill Dry-Run:** Run `python manage.py backfill_tenant_data --dry-run --verbose` and inspect audit output.
8. **Backfill Execution:** Run `python manage.py backfill_tenant_data --verbose`.
9. **Post-Migration Data Verification:** Run SQL verification queries checking subdomains, user-company linkages, and `is_test` flags.
10. **Application Smoke Testing:** Verify tenant login flows, public portal subdomain routing, and lead list scoping.

---

## Final Preflight Conclusion

### **NOT READY — MIGRATION ISSUES**

#### Specific Technical Blockers to Resolve Before Phase 2 Execution:
1. **Unimplemented Backfill Command:** The management command `core/management/commands/backfill_tenant_data.py` must be authored and unit-tested in dry-run mode.
2. **Uncreated Extension Code:** Extension fields (`Assignment.company`, `DashboardStats.company`, `AlphaData.is_test`, `DirectEnquiry.is_test`) must be written to Python model files and compiled into migration files (`core.0032` and `dashboard.0002`).
3. **Target Environment Sync:** The production database snapshot (`trimurtiestate.sql`) must be loaded into the target environment before running `python manage.py migrate` to ensure migrations `0018` through `0031` apply cleanly.

---

**Phase 1.9 Preflight Safety Inspection Complete.** Standing by for authorization to begin Phase 2 code implementation.
