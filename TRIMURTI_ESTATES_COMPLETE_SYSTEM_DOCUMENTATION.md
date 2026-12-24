# Trimurti Estates Multi-Tenant SaaS: Complete System Documentation

**Project Name:** Trimurti Estates CRM & Real Estate Portal (`TrimurtiEstatesForServer`)  
**Architecture Target:** Shared Database + Shared Schema with `company_id`-based Multi-Tenant Isolation  
**Documentation Version:** 1.0 (Post-Phase 6 Integration & Testing)  
**Status:** Architecture Fully Implemented & Tested (42 Automated Unit & Security Tests Passing)

---

## 1. Executive Summary & Introduction

Trimurti Estates is a comprehensive real estate CRM and public property portal. Originally built as a single-tenant Django application, the system has been architecturally transformed into a **secure, scalable Multi-Tenant SaaS platform**. 

Multiple real estate developer and brokerage organizations can now operate independently on a single shared Django instance and database. Each tenant organization ("Company") maintains complete data isolation for properties, leads, enquiries, tasks, rental agreements, dashboard analytics, employee accounts, and a branded public website accessible via dedicated subdomains or custom domains.

---

## 2. Core Multi-Tenant SaaS Architecture

### A. Core Architectural Design Choice
Trimurti Estates uses a **Shared Database + Shared Schema with Foreign Key Tenant Isolation (`company_id`)**. 
- **Why this approach?** Unlike database-per-tenant architectures (which introduce heavy migration overhead and connection pooling limits), the shared schema approach stores all tenant records in the same MySQL tables. Every tenant-owned model references the `core.Company` model via a foreign key (`company = models.ForeignKey('Company', on_delete=models.CASCADE, null=True, blank=True)`) and is indexed (`db_index=True`) for high-performance querying.

### B. Architecture Flow Diagram (Mermaid)

```mermaid
graph TD
    subgraph Client Request
        Browser[Visitor / User Browser] -->|HTTP Request with Hostname| Nginx[Nginx / Reverse Proxy]
    end

    Nginx -->|Forward Request| Django[Django WSGI Server / CRM App]

    subgraph Django Multi-Tenant Request Pipeline
        Django --> TM[TenantMiddleware]
        TM -->|Inspect Hostname / Subdomain| Res[Resolve Company Tenant]
        Res -->|Active Company Found| ReqT[Attach request.tenant]
        Res -->|Super Admin SSO / Override| ReqTAdmin[Attach Super Admin Context]
        ReqT --> View[Django Views / DRF APIs]
        View --> Util[core.tenant_utils.get_tenant_queryset]
        Util --> DB[(MySQL Shared Database)]
    end
```

---

## 3. Tenant Resolution Mechanism (`TenantMiddleware`)

Tenant identity is resolved on every HTTP request by [core/middleware.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/core/middleware.py) using a strict hierarchical resolution order:

1. **Custom Domain Priority:** Checks if the request hostname matches `Company.custom_domain` (e.g. `www.lodhagroup.com`).
2. **Subdomain Priority:** Extracts the leading subdomain component from the hostname (e.g., `koltepatil.trimurtiestate.com` or `koltepatil.localhost:8000`).
3. **Active Provisioning Validation:** Verifies that the resolved company has `IsActive=True` and `provisioning_status='Active'`. Suspended or inactive tenant domains are safely rejected.
4. **Session Authentication & Mismatch Protection:** Authenticated staff users are validated against their assigned `UserMaster.company`. If a user belonging to Tenant A attempts to access Tenant B's subdomain workspace, a tenant mismatch is flagged (`request.tenant_mismatch`) and access is blocked.
5. **Super Admin Global Override:** Authenticated Super Admins (`User ID 2` or Role = `Super Admin`) are permitted to switch workspaces via `X-Tenant-ID` headers or `?tenant_id=` query parameters.

---

## 4. Centralized Data Access Scoping (`core/tenant_utils.py`)

To guarantee that tenant data is never leaked across boundaries, data-scoping utilities are enforced across all views and querysets:

- **`get_tenant_queryset(queryset, request)`:** Automatically scopes any Django QuerySet to `request.tenant` for regular tenant users, while granting Super Admins global visibility. It also filters out test development records (`is_test=False`) unless explicitly authorized by a Super Admin with `?show_test=true`.
- **`verify_tenant_ownership(obj, request)`:** Validates that an object's `company` matches `request.tenant`. Raises `Http404` or `PermissionDenied` on cross-tenant access attempts.
- **`scope_object_to_tenant(instance, request)`:** Automatically binds `instance.company = request.tenant` upon creation, ignoring untrusted user input from form submissions or API payloads.

---

## 5. Automated Tenant Provisioning Service (`core/services/tenant_provisioning.py`)

When a Super Admin approves and creates a new company:
1. **Status Initialization:** Sets `provisioning_status = 'Provisioning'`.
2. **CRM Workspace Setup:** Initializes default system `DataSource` records (Website, 99Acres, NoBroker, MagicBricks, Email, Phone, Walk-in, Facebook, Referral) scoped to the tenant company.
3. **Administrator Creation:** Securely hashes administrator passwords (SHA-256 hex) and creates the initial `UserMaster` record assigned to the `'Tenant Administrator'` role.
4. **Active Activation:** Updates `provisioning_status = 'Active'`.
5. **Atomic Rollback Safety:** Wrapped in `@transaction.atomic`. If any error occurs, partial writes are rolled back and `provisioning_status = 'Failed'` is recorded.

---

## 6. Role-Based Access Control (RBAC) & Permissions

Trimurti Estates enforces strict server-side RBAC via `RoleMaster`:
- **Tenant Administrator:** Full administrative access within the company workspace (employee management, branding, property approvals).
- **Branch Manager / Sales Manager:** Departmental lead assignment and reporting.
- **Sales Executive:** Lead handling, follow-ups, and direct enquiry management.
- **Property Manager / Rental Manager:** Property inventory and lease renewal workflows.
- **Read-only Staff:** View-only access across authorized modules.
- **Privilege Escalation Prevention:** Tenant administrators cannot create Super Admin accounts or assign Super Admin roles.

---

## 7. Automated Test Suite & Regression Verification

The platform includes an extensive automated test suite covering model extensions, backfill commands, tenant provisioning, website branding, and security isolation:
- **Total Unit Tests:** **42 automated test cases** implemented across `core/test_multitenancy_extensions.py`, `core/test_backfill_command.py`, `core/test_security_multitenancy.py`, `core/test_tenant_provisioning.py`, and `core/test_tenant_website.py`.
- **Test Execution Result:** **42 passed, 0 failed, 0 errors** (`python manage.py test --noinput`).
