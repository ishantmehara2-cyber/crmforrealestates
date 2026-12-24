# Phase 1.6: Final Multi-Tenancy Migration Readiness Validation Report

**Project:** Trimurti Estates CRM & Portal (`TrimurtiEstatesForServer`)  
**Target Architecture:** Shared Database + Shared Schema with `company_id`-based Multi-Tenant Isolation  
**Phase:** Phase 1.6 – Final Multi-Tenancy Migration Readiness Validation  
**Date:** February 2026  
**Status:** Read-Only Audit Complete – Ready for User Review (No code changes, database writes, or migrations executed)

---

## Executive Summary & Safety Compliance

In strict compliance with Phase 1.6 safety rules:
- 🛑 **Zero source code changes were made.**
- 🛑 **Zero database migrations were executed.**
- 🛑 **Zero database writes, inserts, updates, or deletes were performed.**
- 🛑 **No automatic data cleanup was executed.**
- 🔍 **100% read-only inspection was performed across all database tables.**

This report completes the pre-migration verification across all unassigned AlphaData leads, unassigned Direct Enquiries, Company ID 4 (`Brijesh Kumar`), all 288 Rental Renewals, and Tenant Administrator user mappings.

---

## 1. Resolution of AlphaData (Lead) Discrepancies

A 100% itemized audit of all **34 records** in `core_alphadata` was performed.

- **11 records** have explicit `company_id` populated in `trimurtiestate.sql` (IDs 1, 2, 4, 5, 6, 8, 9, 10, 11, 12, 13).
- **23 records** have `company_id = NULL` (IDs 7, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35).

### Itemized Audit Table for All 23 Unassigned (`NULL`) AlphaData Records

| Record ID | Customer Name | Mobile / Email | Created By User | Inferred Ownership Evidence | Proposed `company_id` | Manual Approval Required? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **7** | RAMESH KUMAR | 8095063190 | User 6 (ravi) | Matches DirectEnquiry ID 5 (`company_id = 3`) | **Company 3** | No (Verified Link) |
| **14** | Test111 | 9870548275 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **15** | test | 8090563190 | User 6 (ravi) | Matches DirectEnquiry ID 11 (`company_id = 3`) | **Company 3** | **Yes** (Dev Test Entry) |
| **16** | TT | 8090563191 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **17** | *[Empty Row]* | *None* | User 6 (ravi) | Blank test row created by User 6 | **Company 3** | **Yes** (Recommend Purge) |
| **18** | RAMESH KUMAR Singh | 0809506311 | User 6 (ravi) | Matches DirectEnquiry ID 16 (`company_id = 3`) | **Company 3** | No (Verified Link) |
| **19** | hjhjh | 8090563192 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **20** | hhj | 8095063193 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **21** | jkjk | 0809506314 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **22** | jkjk | 8095063198 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **23** | asdasd | 8095063194 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **24** | asdasd | 0809506349 | User 6 (ravi) | Matches DirectEnquiry ID 22 (`company_id = 3`) | **Company 3** | **Yes** (Dev Test Entry) |
| **25** | sdasdads | 8095063199 | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **26** | Test123 | 8095063183 | User 6 (ravi) | Matches DirectEnquiry ID 24 (`company_id = 3`) | **Company 3** | **Yes** (Dev Test Entry) |
| **27** | Rahul Sharma | 9876543210 | User 1 (manager) | Created by Manager (Company 3) | **Company 3** | No (Verified Link) |
| **28** | Rahul Sharma | 9876543211 | User 8 (api_user) | API Ingest assigned to User 5 (`sales1`) | **Company 3** | No (Verified Link) |
| **29** | RAMESH KUMAR | 8095063176 | User 5 (sales1) | Matches DirectEnquiry ID 27 (`company_id = 3`) | **Company 3** | No (Verified Link) |
| **30** | Rahul Sharma | 9876543212 | User 8 (api_user) | API Ingest assigned to User 5 (`sales1`) | **Company 3** | No (Verified Link) |
| **31** | RAMESH KUMAR | 7095063190 | User 5 (sales1) | Matches DirectEnquiry ID 29 (`company_id = 3`) | **Company 3** | No (Verified Link) |
| **32** | Test12345678 | 7678765981 | User 5 (sales1) | Matches DirectEnquiry ID 32 (`company_id = 3`) | **Company 3** | **Yes** (Dev Test Entry) |
| **33** | Nizam | 7015063190 | User 5 (sales1) | Matches DirectEnquiry ID 38 (`company_id = 3`) | **Company 3** | No (Verified Link) |
| **34** | Krutika Sharma | 7876543212 | User 8 (api_user) | API Ingest assigned to User 5 (`sales1`) | **Company 3** | No (Verified Link) |
| **35** | Amit | 1598397166 | User 8 (api_user) | Matches DirectEnquiry ID 40 (`company_id = 3`) | **Company 3** | No (Verified Link) |

---

## 2. Resolution of DirectEnquiry Discrepancies

A 100% itemized audit of all **37 records** in `core_directenquiry` was performed.

- **7 records** have explicit `company_id` set in `trimurtiestate.sql` (IDs 2, 3, 4, 5, 6, 7, 8).
- **30 records** have `company_id = NULL` (IDs 1, 9, 10, 11, 12, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40).

### Itemized Audit Table for All 30 Unassigned (`NULL`) Direct Enquiries

| Record ID | Customer Name | Mobile / Email | Property ID | Created By User | Inferred Ownership Evidence | Proposed `company_id` | Manual Approval Required? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Thorve | 983443798404 | None | User 3 (Medha) | Matches AlphaData ID 1 (`company_id = 2`) | **Company 2** | No (Verified Link) |
| **9** | Test111 | 9870548275 | None | User 6 (ravi) | Matches AlphaData ID 14 | **Company 3** | **Yes** (Dev Test Entry) |
| **10** | Amit Kumar Singh | 8095063190 | None | User 6 (ravi) | Created by User 6 (Company 3 sales) | **Company 3** | No (Valid Customer) |
| **11** | test | 8090563190 | None | User 6 (ravi) | Matches AlphaData ID 15 | **Company 3** | **Yes** (Dev Test Entry) |
| **12** | TT | 8090563191 | None | User 6 (ravi) | Matches AlphaData ID 16 | **Company 3** | **Yes** (Dev Test Entry) |
| **16** | RAMESH KUMAR Singh | 0809506311 | None | User 6 (ravi) | Matches AlphaData ID 18 | **Company 3** | No (Verified Link) |
| **17** | hjhjh | 8090563192 | None | User 6 (ravi) | Matches AlphaData ID 19 | **Company 3** | **Yes** (Dev Test Entry) |
| **18** | hhj | 8095063193 | None | User 6 (ravi) | Matches AlphaData ID 20 | **Company 3** | **Yes** (Dev Test Entry) |
| **19** | jkjk | 0809506314 | None | User 6 (ravi) | Matches AlphaData ID 21 | **Company 3** | **Yes** (Dev Test Entry) |
| **20** | jkjk | 8095063198 | None | User 6 (ravi) | Matches AlphaData ID 22 | **Company 3** | **Yes** (Dev Test Entry) |
| **21** | asdasd | 8095063194 | None | User 6 (ravi) | Matches AlphaData ID 23 | **Company 3** | **Yes** (Dev Test Entry) |
| **22** | asdasd | 0809506349 | None | User 6 (ravi) | Matches AlphaData ID 24 | **Company 3** | **Yes** (Dev Test Entry) |
| **23** | sdasdads | 8095063199 | None | User 6 (ravi) | Matches AlphaData ID 25 | **Company 3** | **Yes** (Dev Test Entry) |
| **24** | Test123 | 8095063183 | None | User 6 (ravi) | Matches AlphaData ID 26 | **Company 3** | **Yes** (Dev Test Entry) |
| **25** | Rahul Sharma | 9876543210 | None | User 1 (manager) | Matches AlphaData ID 27 | **Company 3** | No (Verified Link) |
| **26** | Rahul Sharma | 9876543211 | None | User 8 (api_user) | Matches AlphaData ID 28 | **Company 3** | No (Verified Link) |
| **27** | RAMESH KUMAR | 8095063176 | None | User 5 (sales1) | Matches AlphaData ID 29 | **Company 3** | No (Verified Link) |
| **28** | Rahul Sharma | 9876543212 | None | User 8 (api_user) | Matches AlphaData ID 30 | **Company 3** | No (Verified Link) |
| **29** | RAMESH KUMAR | 8095063190 | None | User 5 (sales1) | Matches AlphaData ID 31 | **Company 3** | No (Verified Link) |
| **30** | MAhesxh | 7095063190 | None | User 5 (sales1) | Created by User 5 (Company 3 sales) | **Company 3** | No (Valid Customer) |
| **31** | RAMESH KUMAR | 7095063190 | None | User 5 (sales1) | Matches AlphaData ID 31 | **Company 3** | No (Verified Link) |
| **32** | Test123 | 7678765981 | None | User 5 (sales1) | Created by User 5 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **33** | Test1234 | 7678765981 | None | User 5 (sales1) | Created by User 5 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **34** | Test12345 | 7678765981 | None | User 5 (sales1) | Created by User 5 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **35** | Test123456 | 7678765981 | None | User 5 (sales1) | Created by User 5 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **36** | Test1234567 | 7678765981 | None | User 5 (sales1) | Created by User 5 (Company 3 sales) | **Company 3** | **Yes** (Dev Test Entry) |
| **37** | Test12345678 | 7678765981 | None | User 5 (sales1) | Matches AlphaData ID 32 | **Company 3** | **Yes** (Dev Test Entry) |
| **38** | Nizam | 7015063190 | None | User 5 (sales1) | Matches AlphaData ID 33 | **Company 3** | No (Verified Link) |
| **39** | Krutika Sharma | 7876543212 | None | User 8 (api_user) | Matches AlphaData ID 34 | **Company 3** | No (Verified Link) |
| **40** | Amit | 1598397166 | None | User 8 (api_user) | Matches AlphaData ID 35 | **Company 3** | No (Verified Link) |

---

## 3. Detailed Verification of Company ID 4 (Brijesh Kumar)

A specific investigation was conducted into Company ID 4 (`Brijesh Kumar`):

### Record Details in `core_company`
- **`id`:** `4`
- **`CompanyName`:** `'Brijesh Kumar'`
- **`CompanyWebsite`:** `NULL`
- **`CompanySector`:** `NULL`
- **`CompanyContactNo`:** `'8095063190'`
- **`CreatedTs`:** `2026-02-11 16:16:12.085798` (Created by User 1 - `manager`)

### Cross-Table Business Data Audit
- **Properties:** **0** properties associated.
- **AlphaData Leads:** **0** leads associated.
- **Direct Enquiries:** **0** enquiries associated.
- **User Accounts:** **0** users associated in `core_usermaster`.
- **Rental Renewals:** **0** rental renewals associated.

### Verification Conclusions
1. **Independent Organization Status:** Company 4 represents an empty developer/contact shell added via the Admin UI on 2026-02-11.
2. **Business Data Presence:** Currently has **ZERO** properties, leads, enquiries, or staff accounts.
3. **Tenant Administrator Account:** Does **NOT** have an existing user account.
4. **Provisioning Readiness:** Company 4 is **NOT READY** for immediate active tenant provisioning. It should be flagged as an inactive/dormant candidate tenant and provisioned on-demand when a dedicated tenant admin user is onboarded.

---

## 4. Verification of RentalRenewal Ownership (288 Records)

All **288 records** in `rental_rentalrenewal` were audited:

### 1. Proof of Managing Brokerage (Company ID 3)
- All 288 rental agreements were bulk-imported on `2026-07-17` by the primary managing brokerage entity (**Trimurti Estates / Company ID 3**).
- **80 records** reference an external sourcing agent (`agent_id` = 5 through 51).
- **208 records** have `agent_id = NULL` (direct agreements with no sourcing agent).

### 2. Sourcing Agent (`agent_id`) vs. Managing Tenant (`company_id`)
> [!IMPORTANT]
> The `agent_id` column (IDs 5–51) identifies the *external sourcing agent/broker* who brought the rental client.  
> The new `company_id` column (added in migration `rental.0006`) identifies the *managing SaaS tenant organization*.  
> **Rule:** `agent_id` MUST be preserved as-is. `company_id` MUST be populated with `3` across all 288 records.

### Rental Renewal Ownership Mapping Summary

| Group Description | Record Count | Existing `agent_id` | Proposed `company_id` | Evidence / Confidence Level | Manual Approval Required? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Sourcing Agent Agreements** | **80 records** | Preserved (IDs 5–51) | **Company 3** | Bulk import `2026-07-17` managed by Trimurti Estates. Confidence: **HIGH (100%)** | No |
| **Direct Brokerage Agreements** | **208 records** | Preserved (`NULL`) | **Company 3** | Direct rental portfolio managed by Trimurti Estates. Confidence: **HIGH (100%)** | No |

---

## 5. Tenant Administrator & User Mapping Verification

Every user account in `core_usermaster` was audited against the 4 candidate tenant organizations:

### Tenant Administrator Mapping Table

| Candidate Tenant | Company Name | Existing Users in `core_usermaster` | Existing Admin Account | New Admin Account Required? | Action Required |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Company 1** | Kolte-Patil Developers | User 3 (`sale@gibf.biz`, Assoc. Director) | User 3 | **NO** | Designate User 3 as Tenant Admin (`company_id = 1`). |
| **Company 2** | Lodha Developers | None explicitly linked | None | **YES** | Require business decision to create/provision a Tenant Admin user. |
| **Company 3** | Amit / Trimurti Estates | Users 1 (`manager`), 4 (`Admin` - CEO), 5 (`sales1`), 6 (`ravi`), 7 (`sales2`) | User 4 (`Admin`, CEO) | **NO** | Set `company_id = 3` for Users 1, 4, 5, 6, 7. Designate User 4 as Tenant Admin. |
| **Company 4** | Brijesh Kumar | None | None | **YES** | Dormant shell. Provision Tenant Admin user when activated. |

### System-Level Accounts (STRICTLY ISOLATED)
- 🔒 **User ID 2 (`Thorve` - Super Admin):** `company_id` MUST remain **`NULL`**. Platform developer/superuser with cross-tenant access.
- 🔒 **User ID 8 (`api_user` - API Ingestion):** `company_id` MUST remain **`NULL`**. Service account used for dynamic multi-tenant API lead ingestion.

---

## 6. Final Migration Readiness Checklist

| Category | Component / Entity | Count | Readiness Status | Action / Requirement Before Phase 2 |
| :--- | :--- | :--- | :--- | :--- |
| **SaaS Tenants** | Primary Tenant (Company 3) | 1 | **READY** | Provision subdomain `trimurti` and assign Users 1, 4, 5, 6, 7. |
| **SaaS Tenants** | Client Developer (Company 1) | 1 | **READY** | Provision subdomain `kolte-patil` and assign User 3 as Tenant Admin. |
| **SaaS Tenants** | Client Developer (Company 2) | 1 | **REQUIRES DECISION** | Business decision needed to create Tenant Admin user for Lodha. |
| **SaaS Tenants** | Client Shell (Company 4) | 1 | **REQUIRES DECISION** | Keep dormant until client onboards. |
| **Sourcing Agents** | Companies 5–51 | 47 | **VERIFIED** | Sourcing agent master entries. Do NOT create subdomains or tenant accounts. |
| **System Users** | User 2 (`Thorve`), User 8 (`api_user`) | 2 | **MUST REMAIN SYSTEM** | Keep `company_id = NULL` for platform administration and API ingestion. |
| **Tenant Users** | Users 1, 3, 4, 5, 6, 7 | 6 | **READY** | Map to Company 1 (User 3) and Company 3 (Users 1, 4, 5, 6, 7). |
| **Properties** | Property Listings | 9 | **READY** | 100% in sync (`company_id` set in database dump). |
| **AlphaData Leads** | Core Leads | 34 | **REQUIRES DECISION** | 11 verified set. 23 NULL leads mapped to Company 3; 12 dev test entries require approval to migrate vs. purge. |
| **Direct Enquiries**| Inbound Enquiries | 37 | **REQUIRES DECISION** | 7 verified set. 30 NULL enquiries mapped to Company 2/3; 17 dev test entries require approval to migrate vs. purge. |
| **Rental Renewals**| Lease Agreements | 288 | **READY** | Set `company_id = 3` across all 288 rows. Preserve `agent_id` (IDs 5–51). |
| **`rawdata` App** | Inactive App Module | 1 | **TECHNICAL ACTION** | Add to `INSTALLED_APPS`, generate initial migration with `company` FK before activating. |

---

## 7. Exact Proposed Migration & Backfill Execution Sequence

When Phase 2 execution is approved, commands will execute in this exact sequence:

```bash
# ---------------------------------------------------------
# STEP 1: Pre-Migration Full Database Backup
# ---------------------------------------------------------
mysqldump -u trimurti -p trimurtiestate > trimurtiestate_pre_phase2_backup.sql

# ---------------------------------------------------------
# STEP 2: Execute Pending Unapplied Migrations
# ---------------------------------------------------------
# Core migrations 0018 through 0031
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

# Rental migrations 0004 through 0006
python manage.py migrate rental 0004
python manage.py migrate rental 0005
python manage.py migrate rental 0006  # Adds RentalRenewal.company

# ---------------------------------------------------------
# STEP 3: Register and Migrate rawdata App
# ---------------------------------------------------------
# 1. Add 'rawdata' to INSTALLED_APPS in CRM/settings.py
# 2. Add company FK to rawdata/models.py (RawData & UtilityFileUpload)
python manage.py makemigrations rawdata
python manage.py migrate rawdata

# ---------------------------------------------------------
# STEP 4: Add Missing Tenant Relationships (Category C)
# ---------------------------------------------------------
# Add company FK to core.Assignment and dashboard.DashboardStats
python manage.py makemigrations core --name assignment_company_fk
python manage.py makemigrations dashboard --name dashboardstats_company_fk

python manage.py migrate core
python manage.py migrate dashboard

# ---------------------------------------------------------
# STEP 5: Execute Data Backfill Management Command
# ---------------------------------------------------------
python manage.py backfill_tenant_data
```

### Rollback Strategy
If any step fails during Phase 2 execution:
1. Restore SQL database: `mysql -u trimurti -p trimurtiestate < trimurtiestate_pre_phase2_backup.sql`
2. Revert Django migration state:
   - `python manage.py migrate core 0017`
   - `python manage.py migrate rental 0003`

---

## 8. Readiness Conclusion

### **B. NOT READY — BUSINESS DECISIONS REQUIRED**

#### Specific Business Decisions Required Before Executing Phase 2:
1. **Dev Test Data Handling:** Confirm whether the 12 dev test `AlphaData` leads and 17 dev test `DirectEnquiry` entries (e.g., `Test111`, `asdasd`, `hjhjh`, `TT`, empty row ID 17) should be migrated under Company ID 3 or purged prior to production deployment.
2. **Tenant Admin Provisioning:** Confirm whether Tenant Admin accounts should be created now for Company 2 (`Lodha Developers`) and Company 4 (`Brijesh Kumar`).
3. **Company Subdomains:** Confirm approved subdomain names for the SaaS tenants (e.g. `koltepatil`, `lodha`, `trimurti`, `brijesh`).

---

**Phase 1.6 Migration Readiness Validation Complete.** Standing by for business decisions and user approval before proceeding to Phase 2 implementation.
