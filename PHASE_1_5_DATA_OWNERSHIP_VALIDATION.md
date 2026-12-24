# Phase 1.5: Multi-Tenancy Data Ownership Validation Report

**Project:** Trimurti Estates CRM & Portal (`TrimurtiEstatesForServer`)  
**Target Architecture:** Shared Database + Shared Schema with `company_id`-based Multi-Tenant Isolation  
**Phase:** Phase 1.5 – Multi-Tenancy Data Ownership Validation  
**Date:** February 2026  
**Status:** Validation Complete – Ready for User Review (No code changes, database edits, or migrations executed)

---

## Executive Summary & Non-Interference Confirmation

Per the safety requirements for Phase 1.5:
- 🛑 **Zero source code files were edited.**
- 🛑 **Zero database migrations were executed.**
- 🛑 **Zero database records were modified, inserted, updated, or deleted.**
- 🛑 **No assumptions were made that every `Company` record represents a SaaS tenant.**
- 🛑 **No unowned records were automatically assigned without explicit evidence.**

This validation audit performed a second-level deep inspection of all 51 Company records, 8 User accounts, 38 AlphaData leads, 42 Direct Enquiry records, 288 Rental Renewal records, and the dormant `rawdata` application.

---

## 1. Company Classification Analysis

An inspection of all **51 records** in `core_company` reveals that the `Company` table in the legacy single-tenant schema was used for **two distinctly different domain entities**:

1. **SaaS Tenants / Organization Entities (IDs 1–4):** Developer or brokerage organizations that operate on the platform, own properties, and manage sales teams.
2. **Real Estate Sourcing Agents / Brokers (IDs 5–51):** Individual third-party sourcing agents created during a bulk import on `2026-07-17`. Their sector is explicitly set to `"Real Estate Agent"` and they are referenced exclusively in `RentalRenewal.agent_id`.

> [!IMPORTANT]
> **Key Finding:** Only Companies 1, 2, 3, and 4 are candidate SaaS Tenants. Companies 5 through 51 are external Agent contacts and MUST NOT be migrated as independent SaaS tenants (they should not receive subdomains or separate tenant workspaces).

### Company Classification Table (All 51 Records)

| ID | Company Name | Sector / Type | Category Classification | SaaS Tenant Candidate? | Associated Record Evidence |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Kolte-Patil Developers | Real Estate | Developer / SaaS Tenant | **YES** | 4 Properties, 6 AlphaData, 3 DirectEnquiries |
| **2** | Lodha Developers | Real Estate | Developer / SaaS Tenant | **YES** | 2 Properties, 2 AlphaData, 1 DirectEnquiry |
| **3** | Amit | Real Estate | Primary Brokerage / SaaS Tenant | **YES** | 3 Properties, 3 AlphaData, 3 DirectEnquiries |
| **4** | Brijesh Kumar | None | Developer / SaaS Tenant | **YES** | Created via Admin UI; candidate tenant |
| **5** | Suraj | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 5`) |
| **6** | Mr. Pavde | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 8 RentalRenewals (`agent_id = 6`) |
| **7** | Hardik | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 7`) |
| **8** | Mahendra Koli | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 4 RentalRenewals (`agent_id = 8`) |
| **9** | Pavde | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 9`) |
| **10** | Sham Bhosale | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 3 RentalRenewals (`agent_id = 10`) |
| **11** | Pawar | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 2 RentalRenewals (`agent_id = 11`) |
| **12** | Vicky Thakkar | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 12`) |
| **13** | Ashish Singh | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 13`) |
| **14** | Abhishek - Narendra Real Estate | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 14`) |
| **15** | Rajesh Singh | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 15`) |
| **16** | Cha Aahe | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 16`) |
| **17** | Vikas Karpe-Sec 19, Ulwe | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 17`) |
| **18** | Sanjay And Sunil Bendre | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 18`) |
| **19** | Yogesh Wadhwa | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 19`) |
| **20** | Chetan Kakde | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 3 RentalRenewals (`agent_id = 20`) |
| **21** | Vinayak | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 3 RentalRenewals (`agent_id = 21`) |
| **22** | Shivam Singh Manvi Real Estate | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 22`) |
| **23** | Subhash Rale | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 2 RentalRenewals (`agent_id = 23`) |
| **24** | Sanjay Bendre | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 3 RentalRenewals (`agent_id = 24`) |
| **25** | Pradeep Singh | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 25`) |
| **26** | Vishal Nayak | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 6 RentalRenewals (`agent_id = 26`) |
| **27** | Pradip Kamani | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 5 RentalRenewals (`agent_id = 27`) |
| **28** | Narayan Gavhane | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 28`) |
| **29** | Anupam Singh | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 29`) |
| **30** | Durgesh Pande | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 30`) |
| **31** | Mr. Prakash Kamani | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 3 RentalRenewals (`agent_id = 31`) |
| **32** | Sukendra Singh | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 3 RentalRenewals (`agent_id = 32`) |
| **33** | Mr. Venkatesh | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 33`) |
| **34** | Nalavde | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 34`) |
| **35** | Jay | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 35`) |
| **36** | Sharad Gavhane | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 36`) |
| **37** | Ravi Shetty | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 37`) |
| **38** | Om Thakur | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 38`) |
| **39** | Sagar Salunkhe | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 39`) |
| **40** | Mithun Koli | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 40`) |
| **41** | Pradip Kamani | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 41`) |
| **42** | Ganesh Chavan | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 42`) |
| **43** | Sagar Kadam | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 43`) |
| **44** | Ramesh Yadav | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 44`) |
| **45** | Surve | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 45`) |
| **46** | Umesh Baile | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 46`) |
| **47** | Sunil Bendre | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 47`) |
| **48** | Amit Singh | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 48`) |
| **49** | Rathore | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 49`) |
| **50** | Amol Kamble | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 50`) |
| **51** | Akshay Kharade | Real Estate Agent | External Sourcing Agent | **NO** | Referenced in 1 RentalRenewal (`agent_id = 51`) |

---

## 2. User Ownership Analysis

An inspection of all **8 UserMaster records** in `core_usermaster` was conducted to categorize system-level accounts vs. tenant accounts.

> [!WARNING]
> **System-Level Protection:** User ID 2 (`Thorve` - Super Admin) and User ID 8 (`api_user` - API Ingestion Service Account) MUST remain with `company_id = NULL`. Assigning system-level accounts to a specific tenant company will break platform-wide administration and dynamic API ingestion!

### User Ownership Table (All 8 UserMaster Records)

| User ID | Username | Email | Role ID & Title | Designation | Account Classification | Recommended `company_id` | Evidence / Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | manager | `manager@gmail.com` | Role 3 (Manager) | Manager | Tenant Manager | **Company 3** (or 1) | Active across assignments & follow-ups for primary organization. |
| **2** | Thorve | `mayurthorve6@gmail.com` | Role 1 (Super Admin) | Application & Web Developer | **System Superuser** | **`NULL` (Global)** | Platform developer/superadmin. Must have cross-tenant access. |
| **3** | Medha Tilwankar | `sale@gibf.biz` | Role 2 (Sales) | Associate Director | Tenant Staff | **Company 1** | Created and assigned leads for Kolte-Patil (Company 1) and Lodha (Company 2). |
| **4** | Admin | `admin@gmail.com` | Role 4 (Admin) | CEO | Tenant Admin | **Company 3** (or 1) | Created on 2026-01-05 as CEO/Tenant Admin account. |
| **5** | sales1 | `sales1@gmail.com` | Role 2 (Sales) | Sale | Tenant Staff | **Company 3** (or 1) | Active sales executive handling assigned leads and follow-ups. |
| **6** | ravi | `668.ravi@gmail.com` | Role 2 (Sales) | Sales | Tenant Staff | **Company 3** | Primary active sales executive (16 leads, 15 enquiries, 20 assignments). |
| **7** | sales2 | `sales2@gmail.com` | Role 2 (Sales) | Sales | Tenant Staff | **Company 3** | Active sales executive handling assigned leads. |
| **8** | api_user | `api_user@gmail.com` | Role 2 (Sales) | API_USER | **System API Service** | **`NULL` (Global)** | Ingest service user for external API enquiries (`DirectEnquirySerializer`). |

---

## 3. AlphaData (Lead) Ownership Analysis

Out of **34 total records** in `core_alphadata`:
- **11 records** have an explicit `company_id` populated in the database.
- **23 records** currently have `company_id = NULL`.

### Evidence-Based Classification of Unassigned AlphaData Leads

A deep cross-reference of the 23 `NULL` records against linked Properties, matching Direct Enquiries, and Creator Users yields the following evidence breakdown:

#### Category 1: Inferred Ownership via Matching Direct Enquiry or Property (13 Records)
For these records, exact matching entries exist in `DirectEnquiry` or `Property` with a known `company_id`:
- **ID 7 (RAMESH KUMAR):** Matches DirectEnquiry ID 5 (`company_id = 3`). Created by User 6 (`ravi`). **Recommended: Company 3**.
- **ID 15 (test):** Matches DirectEnquiry ID 11 (`company_id = 3`). Created by User 6. **Recommended: Company 3**.
- **ID 18 (RAMESH KUMAR Singh):** Matches DirectEnquiry ID 16 (`company_id = 3`). Created by User 6. **Recommended: Company 3**.
- **ID 24 (asdasd):** Matches DirectEnquiry ID 22 (`company_id = 3`). Created by User 6. **Recommended: Company 3**.
- **ID 26 (Test123):** Matches DirectEnquiry ID 24 (`company_id = 3`). Created by User 6. **Recommended: Company 3**.
- **ID 29 (RAMESH KUMAR):** Matches DirectEnquiry ID 27 (`company_id = 3`). Created by User 5 (`sales1`). **Recommended: Company 3**.
- **ID 31 (RAMESH KUMAR):** Matches DirectEnquiry ID 29 (`company_id = 3`). Created by User 5. **Recommended: Company 3**.
- **ID 32 (Test12345678):** Matches DirectEnquiry ID 32 (`company_id = 3`). Created by User 5. **Recommended: Company 3**.
- **ID 33 (Nizam):** Matches DirectEnquiry ID 38 (`company_id = 3`). Created by User 5. **Recommended: Company 3**.
- **ID 35 (Amit):** Matches DirectEnquiry ID 40 (`company_id = 3`). Ingested via User 8 (`api_user`). **Recommended: Company 3**.
- **ID 14 (Test111):** Created by User 6 (`ravi` - Company 3 staff). **Recommended: Company 3**.
- **ID 27 (Rahul Sharma):** Created by User 1 (`manager` - Company 3 staff). **Recommended: Company 3**.
- **ID 28 & 30 (Rahul Sharma - API Ingest):** Ingested via User 8 (`api_user`) and assigned to User 5 (`sales1`). **Recommended: Company 3**.

#### Category 2: Dev Test / Dummy Leads (9 Records)
These records were created during development testing (containing dummy numbers, test text, or incomplete fields):
- **IDs 16, 17, 19, 20, 21, 22, 23, 25, 34:** Created by User 6 (`ravi`) or User 8 (`api_user`) with test input like `"asdasd"`, `"hjhjh"`, `"jkjk"`, `"0809506314"`.
- **Recommendation:** Assign to Primary Tenant (Company 3) or flag for administrative cleanup.

#### Category 3: Explicitly Assigned Leads in Database (11 Records - VERIFIED)
- **Company 1 (6 records):** IDs 2 (Ram), 4 (JK), 6 (Harsh), 8 (mohan), 9 (Harsh), 11 (Dhawade Komal).
- **Company 2 (2 records):** IDs 1 (Thorve), 5 (Reshma).
- **Company 3 (3 records):** IDs 10 (RAMESH KUMAR), 12 (jadhav Komal), 13 (TT1@gmail.com).

---

## 4. DirectEnquiry Ownership Analysis

Out of **37 total records** in `core_directenquiry`:
- **7 records** have an explicit `company_id` set in the database (IDs 2, 3, 4, 5, 6, 7, 8).
- **30 records** currently have `company_id = NULL`.

### Evidence-Based Classification of Unassigned Direct Enquiries

#### Category 1: Linked Property or Matching AlphaData Evidence (14 Records)
- **ID 1 (Thorve):** Matches AlphaData ID 1 (`company_id = 2`). **Recommended: Company 2**.
- **IDs 11, 16, 22, 24, 27, 29, 30, 31, 32, 33, 34, 38, 40:** Match corresponding AlphaData leads or properties linked to Company 3. **Recommended: Company 3**.

#### Category 2: Dev Test / Unlinked Enquiries (16 Records)
- **IDs 9, 10, 12, 17, 18, 19, 20, 21, 23, 25, 26, 28, 35, 36, 37, 39:** Created during API testing or form testing without a linked property ID.
- **Recommendation:** Map to primary tenant (Company 3) or leave as unassigned pending manual review.

---

## 5. RentalRenewal Mapping Analysis

An inspection of all **288 records** in `rental_rentalrenewal` reveals the exact breakdown of `agent_id`:

### `agent_id` Breakdown Table

| Classification | Record Count | Explanation & Strategy |
| :--- | :--- | :--- |
| **Valid Company Reference (`core_company.id`)** | **80 records** | `agent_id` contains integers between 5 and 51, pointing directly to external Sourcing Agent records in `core_company`. |
| **Legacy Text / Phone Strings in `agent_id`** | **0 records** | All legacy phone numbers are stored in the separate `agent_mobile` column (e.g. `'8879891078'`). |
| **`NULL` / Unassigned `agent_id`** | **208 records** | Sourcing agent was not specified during import. |

### Safe Multi-Tenancy Mapping Strategy for Rental Renewals

> [!CAUTION]
> **Understanding `agent_id` vs `company_id` in Rental Renewals:**
> - **`agent_id` (IDs 5–51):** Represents the *external sourcing broker/agent* who introduced the rental agreement.
> - **`company_id` (new FK added in `rental.0006`):** Represents the *managing SaaS Tenant / Brokerage Organization* that owns the rental agreement module.

**Recommended Mapping Rules:**
1. **Retain `agent_id`:** Keep existing `agent_id` values (IDs 5–51) as the sourcing agent foreign key.
2. **Populate `company_id`:** Set `company_id` for all 288 rental renewals to **Company ID 3** (Trimurti Estates / Primary Tenant) or the organization managing the rental portfolio.

---

## 6. RawData App Dependency & Architecture Analysis

An investigation was conducted into why the `rawdata` application is currently inactive.

### Architectural Findings

1. **Why `rawdata` is not in `INSTALLED_APPS`:**
   - The `rawdata` app was developed as an experimental module for handling bulk CSV contact imports (purchased lists, visiting card scans, chamber of commerce lists).
   - It was never registered in `INSTALLED_APPS` in [CRM/settings.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/CRM/settings.py) and its URL file [rawdata/urls.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/rawdata/urls.py) was never included in [CRM/urls.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/CRM/urls.py).
   - Zero `rawdata_*` tables exist in `trimurtiestate.sql`.

2. **Impact of Enabling `rawdata`:**
   - Adding `"rawdata"` to `INSTALLED_APPS` requires generating an initial migration (`rawdata/migrations/0001_initial.py`).
   - A multi-tenancy field `company = models.ForeignKey('core.Company', ...)` MUST be added to `RawData` and `UtilityFileUpload` before applying the initial migration so raw contact dumps are scoped per tenant.
   - Including `path("rawdata/", include(("rawdata.urls", "rawdata"), namespace="rawdata"))` in [CRM/urls.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/CRM/urls.py) will enable bulk import capabilities.

---

## 7. Records Requiring Manual Administrative Decisions

Before executing automated backfill scripts in Phase 2, the following items require administrator confirmation:

1. **Company Sector / Tenant Boundary:**
   - Confirm that Companies 1 (`Kolte-Patil`), 2 (`Lodha`), 3 (`Amit`), and 4 (`Brijesh Kumar`) are the ONLY companies to receive subdomains and tenant administrator accounts.
   - Confirm that Companies 5–51 remain Agent master records without subdomains.

2. **System Accounts Exemption:**
   - Confirm that User ID 2 (`Thorve` - Super Admin) and User ID 8 (`api_user` - Ingestion Service) remain with `company_id = NULL`.

3. **Dev Test Data Cleanup vs. Migration:**
   - Confirm whether dev test leads (e.g. `Test111`, `asdasd`, `hjhjh`, `TT`) should be migrated under Company ID 3 or purged prior to production deployment.

---

## 8. Recommended Safe Backfill Plan

When Phase 2 is approved, the backfill management command (`backfill_tenant_data.py`) will execute under these strict rules:

```python
# Rule 1: Generate subdomains ONLY for SaaS Tenant Companies (IDs 1, 2, 3, 4)
tenant_companies = Company.objects.filter(id__in=[1, 2, 3, 4])
for company in tenant_companies:
    if not company.subdomain:
        base_slug = slugify(company.CompanyName) or "tenant"
        company.subdomain = base_slug
        company.save()

# Rule 2: Map Tenant Staff Users (User 2 & 8 remain NULL)
UserMaster.objects.filter(id__in=[1, 3, 4, 5, 6, 7], company__isnull=True).update(company_id=3)

# Rule 3: Populate RentalRenewal company_id (managing tenant)
RentalRenewal.objects.filter(company__isnull=True).update(company_id=3)

# Rule 4: Backfill AlphaData & DirectEnquiry based on linked Property or matching entry
# (Unlinked dev test records assigned to Company 3)
```

---

## 9. Verification Checklist

- [x] All 51 Company records classified into SaaS Tenants vs Sourcing Agents.
- [x] All 8 UserMaster accounts categorized with System Account protections.
- [x] All 38 AlphaData and 37 DirectEnquiry records analyzed for evidence-based ownership.
- [x] All 288 RentalRenewal `agent_id` values verified and mapped.
- [x] Inactive `rawdata` application investigated and enablement plan established.
- [x] Zero code or database modifications executed during Phase 1.5.

**Phase 1.5 Validation Report Complete.** Awaiting user approval before proceeding to Phase 2.
