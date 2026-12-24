# Trimurti Estates Multi-Tenant SaaS: Local Setup & Troubleshooting Guide

**Document Version:** 1.0  
**Target Environment:** Local Windows Development (Python 3.10+, MySQL / MariaDB)  
**Status:** Beginner-Friendly Operational Guide

---

## 1. Local Setup Instructions (Windows Beginner's Guide)

### Step 1: Open Project Folder
1. Open Windows File Explorer and navigate to the project directory:  
   `C:\Users\Lenovo\Downloads\TrimurtiEstatesForServer (2) (1)\TrimurtiEstatesForServer`
2. Open Command Prompt (`cmd`) or PowerShell inside this folder.

### Step 2: Activate Virtual Environment
Run the following command to activate your Python virtual environment (or create one if needed):
```bash
# If using virtualenv / venv
venv\Scripts\activate
```

### Step 3: Install Dependencies
Ensure all required packages are installed:
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Settings
Verify database connection parameters in [CRM/settings.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/CRM/settings.py):
- Host: `127.0.0.1`
- Port: `3307` (or your local MySQL port)
- Database Name: `trimurtiestate`

### Step 5: Verify Database Connection Safely
Run Django system checks to confirm database connectivity and configuration integrity:
```bash
python manage.py check
```
*(Expected output: `System check identified no issues (0 silenced).`)*

### Step 6: Run Automated Unit Tests
To verify all 42 multi-tenant integration and security tests pass cleanly:
```bash
python manage.py test core --noinput
```
*(Expected output: `Ran 42 tests in ~2s. OK`)*

### Step 7: Start Django Development Server
```bash
python manage.py runserver 8000
```
Open your browser and navigate to `http://127.0.0.1:8000/`.

---

## 2. Troubleshooting Guide

| Issue / Symptom | Possible Cause | Diagnostic Step | Safe Resolution |
| :--- | :--- | :--- | :--- |
| **Website does not open / Connection Refused** | Server not running. | Check terminal for running `runserver`. | Run `python manage.py runserver 8000`. |
| **Database connection error (Access Denied / Port 3307)** | MySQL service stopped or port mismatch. | Check MySQL service status in Windows Services. | Start MySQL service; verify port in [CRM/settings.py](file:///C:/Users/Lenovo/Downloads/TrimurtiEstatesForServer%20%282%29%20%281%29/TrimurtiEstatesForServer/CRM/settings.py). |
| **Tenant not found / Subdomain does not resolve** | Subdomain slug does not exist in `core_company`. | Check company table in database. | Ensure company has a valid `subdomain` and `IsActive=True`. |
| **Tenant login fails with "Unauthorized tenant access"** | User attempting login on wrong company subdomain (tenant mismatch). | Check user's assigned `company_id`. | Log in using the correct company subdomain URL. |
| **Properties are missing or blank dashboard** | Tenant scoping filtering out unassigned records. | Inspect `request.tenant` in view/middleware. | Ensure user is correctly linked to company in `core_usermaster`. |
| **Static files do not load correctly** | `STATIC_URL` or `STATIC_ROOT` configuration issue. | Run `python manage.py collectstatic`. | Verify static directory paths in settings. |
