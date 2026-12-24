"""
import_rental_agreements.py

Reads the CLEANED "Agreement_Register_Formatted.xlsx" file (the one with
the "Agreements" sheet and columns PROPERTY NAME / TENANT NAME / ... /
REMARKS) and inserts the records into the Company (as agents) and
RentalRenewal Django models.

WHAT IT DOES
------------
1. Reads every data row of the "Agreements" sheet.
2. Any row whose REMARKS column is non-empty (missing rent, ambiguous
   date, multiple rent values on one row, etc.) is SKIPPED from the DB
   import (written to a CSV so you can fix and re-run later).
3. For every remaining row that has an agent, get_or_create's a Company
   row - deduped by mobile number where a mobile is present, otherwise
   deduped by name.
4. Creates a RentalRenewal row per remaining agreement:
     - manual_property_name  <- PROPERTY NAME (property FK left blank)
     - agent                 <- FK to the Company row from step 3 (or None)
     - remarks                <- "Rent-Amount: X, Deposit-Amount: Y,
                                   Commission-Amount: Z" (NA if missing)
     - generic_text2          <- LIGHT BILL
     - generic_text3          <- NOC DATE (kept as text, matches source)
5. Idempotent: re-running the script will not create duplicate
   RentalRenewal rows (matched on tenant_mobile + start_date +
   manual_property_name) or duplicate Company rows (matched on
   CompanyContactNo, or CompanyName when there's no number).

USAGE
-----
    python import_rental_agreements.py /path/to/Agreement_Register_Formatted.xlsx
    python import_rental_agreements.py /path/to/Agreement_Register_Formatted.xlsx --dry-run
    python import_rental_agreements.py /path/to/Agreement_Register_Formatted.xlsx --include-flagged

BEFORE RUNNING
--------------
- Set DJANGO_SETTINGS_MODULE below (or export it in your shell) to your
  project's settings module.
- Update the two `from ... import` lines under "DJANGO MODELS" to match
  where Company / RentalRenewal / UserMaster actually live in your project.
- `pip install openpyxl` if it isn't already part of your project's deps.
"""

import argparse
import csv
import datetime
import os
import sys

# ---------------------------------------------------------------------------
# DJANGO BOOTSTRAP - adjust to your project
# ---------------------------------------------------------------------------
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "CRM.settings")

import django  # noqa: E402

django.setup()

from django.db import transaction  # noqa: E402

# ---------------------------------------------------------------------------
# DJANGO MODELS - adjust the import paths to your app
# ---------------------------------------------------------------------------
from core.models import Company        # <-- confirm this matches your project
from rental.models import RentalRenewal  # <-- confirm this matches your project

import openpyxl  # noqa: E402


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def clean(v):
    if v is None:
        return ""
    return str(v).strip()


def parse_date(v):
    """The formatted sheet stores dates as dd/mm/yyyy text (or a native
    Excel date). Returns a date object, or None if empty/unparseable."""
    if v is None or v == "":
        return None
    if isinstance(v, datetime.datetime):
        return v.date()
    if isinstance(v, datetime.date):
        return v
    s = str(v).strip()
    try:
        return datetime.datetime.strptime(s, "%d/%m/%Y").date()
    except Exception:
        return None


def title_name(name):
    name = name.strip()
    return name.title() if name.isupper() else name


def amt_or_na(v):
    v = (v or "").strip()
    return v if v else "NA"


# ---------------------------------------------------------------------------
# EXCEL -> LIST OF PARSED ROW DICTS
# ---------------------------------------------------------------------------

# Maps the "Agreements" sheet header text -> our internal field name.
COLUMN_MAP = {
    "PROPERTY NAME": "property_name",
    "TENANT NAME": "tenant_name",
    "TENANT MOBILE": "tenant_mobile",
    "OWNER NAME": "owner_name",
    "OWNER MOBILE": "owner_mobile",
    "STATRT DATE": "start_date_raw",
    "TOTAL MONTH": "total_months_raw",
    "END DATE": "end_date_raw",
    "AGENT NAME": "agent_name",
    "AGENT MOBILE": "agent_mobile",
    "NOC DATE": "noc_date",
    "LIGHT BILL": "light_bill",
    "RENT": "rent",
    "DEPOSIT": "deposit",
    "COMMISSION": "commission",
    "REMARKS": "remarks_raw",
}


def parse_workbook(path, sheet_name="Agreements"):
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet_name]

    header_row = [clean(c.value) for c in ws[1]]
    col_index = {}
    for idx, header in enumerate(header_row, start=1):
        field = COLUMN_MAP.get(header)
        if field:
            col_index[field] = idx

    missing = set(COLUMN_MAP.values()) - set(col_index.keys())
    if missing:
        raise ValueError(
            f"Expected columns missing from sheet '{sheet_name}': {missing}. "
            f"Found headers: {header_row}"
        )

    rows = []
    for r in range(2, ws.max_row + 1):
        def cell(field):
            return ws.cell(r, col_index[field]).value

        property_name = clean(cell("property_name"))
        if not property_name:
            continue  # blank row, skip

        tenant_name = clean(cell("tenant_name"))
        tenant_mobile = clean(cell("tenant_mobile"))
        owner_name = clean(cell("owner_name"))
        owner_mobile = clean(cell("owner_mobile"))
        start_date = parse_date(cell("start_date_raw"))
        end_date = parse_date(cell("end_date_raw"))
        total_months_raw = clean(cell("total_months_raw"))
        agent_name = title_name(clean(cell("agent_name"))) if clean(cell("agent_name")) else ""
        agent_mobile = clean(cell("agent_mobile"))
        noc_date = clean(cell("noc_date"))
        light_bill = clean(cell("light_bill"))
        rent = clean(cell("rent"))
        deposit = clean(cell("deposit"))
        commission = clean(cell("commission"))
        remarks_raw = clean(cell("remarks_raw"))  # the discrepancy flag from the earlier pass

        try:
            total_months = int(total_months_raw)
        except Exception:
            total_months = None

        # This row is flagged if the sheet's REMARKS column already has a
        # discrepancy note, or if a required field didn't come through clean.
        flags = []
        if remarks_raw:
            flags.append(remarks_raw)
        if not start_date:
            flags.append("Start date missing/unparseable")
        if total_months is None:
            flags.append("Total months not a clean integer")

        rows.append({
            "row_number": r,
            "property_name": property_name,
            "tenant_name": tenant_name,
            "tenant_mobile": tenant_mobile,
            "owner_name": owner_name,
            "owner_mobile": owner_mobile,
            "start_date": start_date,
            "total_months": total_months,
            "end_date": end_date,
            "agent_name": agent_name,
            "agent_mobile": agent_mobile,
            "noc_date": noc_date,
            "light_bill": light_bill,
            "rent": rent,
            "deposit": deposit,
            "commission": commission,
            "flags": flags,
        })
    return rows


# ---------------------------------------------------------------------------
# DB IMPORT
# ---------------------------------------------------------------------------

def get_or_create_agent(agent_name, agent_mobile, dry_run, stats):
    """Dedup by mobile number when present, else by name."""
    if not agent_name:
        return None

    if agent_mobile:
        company = Company.objects.filter(CompanyContactNo=agent_mobile).first()
    else:
        company = Company.objects.filter(CompanyName__iexact=agent_name).first()

    if company:
        return company

    if dry_run:
        stats["agents_to_create"] += 1
        return None

    company = Company.objects.create(
        CompanyName=agent_name,
        CompanyContactNo=agent_mobile or None,
        CompanySector="Real Estate Agent",
        IsActive=True,
    )
    stats["agents_created"] += 1
    return company


def import_rows(rows, dry_run=False, include_flagged=False):
    stats = {
        "total_rows": len(rows),
        "skipped_flagged": 0,
        "rentals_created": 0,
        "rentals_skipped_existing": 0,
        "agents_created": 0,
        "agents_to_create": 0,
        "errors": 0,
    }
    skipped_detail = []

    for row in rows:
        if row["flags"] and not include_flagged:
            stats["skipped_flagged"] += 1
            skipped_detail.append(row)
            continue

        try:
            with transaction.atomic():
                agent = get_or_create_agent(
                    row["agent_name"], row["agent_mobile"], dry_run, stats
                )

                remarks_text = (
                    f"Rent-Amount: {amt_or_na(row['rent'])}, "
                    f"Deposit-Amount: {amt_or_na(row['deposit'])}, "
                    f"Commission-Amount: {amt_or_na(row['commission'])}"
                )

                # idempotency check
                exists = RentalRenewal.objects.filter(
                    tenant_mobile=row["tenant_mobile"],
                    start_date=row["start_date"],
                    manual_property_name=row["property_name"],
                ).exists()
                if exists:
                    stats["rentals_skipped_existing"] += 1
                    continue

                if dry_run:
                    stats["rentals_created"] += 1
                    continue

                RentalRenewal.objects.create(
                    property=None,
                    manual_property_name=row["property_name"],
                    tenant_name=row["tenant_name"],
                    tenant_mobile=row["tenant_mobile"],
                    owner_name=row["owner_name"],
                    owner_mobile=row["owner_mobile"],
                    start_date=row["start_date"],
                    total_months=row["total_months"],
                    agent=agent,
                    agent_mobile=row["agent_mobile"],
                    remarks=remarks_text,
                    generic_text2=row["light_bill"] or None,
                    generic_text3=row["noc_date"] or None,
                )
                stats["rentals_created"] += 1

                if dry_run:
                    # roll back everything created in this iteration
                    raise RuntimeError("dry-run-rollback")

        except RuntimeError as e:
            if str(e) != "dry-run-rollback":
                stats["errors"] += 1
                print(f"[ERROR] row {row['row_number']}: {e}")
        except Exception as e:
            stats["errors"] += 1
            print(f"[ERROR] row {row['row_number']} ({row['property_name']}): {e}")

    return stats, skipped_detail


def write_skipped_csv(skipped_detail, out_path):
    if not skipped_detail:
        return
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["row_number", "property_name", "tenant_name", "owner_name",
                          "start_date", "total_months", "rent", "deposit", "commission",
                          "flags"])
        for row in skipped_detail:
            writer.writerow([
                row["row_number"], row["property_name"], row["tenant_name"],
                row["owner_name"], row["start_date"], row["total_months"],
                row["rent"], row["deposit"], row["commission"],
                "; ".join(row["flags"]),
            ])
    print(f"Skipped rows written to: {out_path}")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Import rental agreements Excel into Django models.")
    parser.add_argument("excel_path", help="Path to the Agreement_Register_Formatted.xlsx file")
    parser.add_argument("--sheet-name", default="Agreements",
                         help="Name of the sheet holding the table (default: Agreements)")
    parser.add_argument("--dry-run", action="store_true",
                         help="Parse and report what WOULD happen, without writing to the DB")
    parser.add_argument("--include-flagged", action="store_true",
                         help="Also import rows that have a data-quality flag (not recommended)")
    parser.add_argument("--skipped-csv", default="skipped_rows.csv",
                         help="Where to write the rows that were skipped due to flags")
    args = parser.parse_args()

    print(f"Reading: {args.excel_path} (sheet: {args.sheet_name})")
    rows = parse_workbook(args.excel_path, sheet_name=args.sheet_name)
    print(f"Parsed {len(rows)} data rows.")

    stats, skipped_detail = import_rows(
        rows, dry_run=args.dry_run, include_flagged=args.include_flagged
    )

    write_skipped_csv(skipped_detail, args.skipped_csv)

    print("\n----- SUMMARY -----")
    for k, v in stats.items():
        print(f"{k}: {v}")
    if args.dry_run:
        print("\nDRY RUN - nothing was written to the database.")


if __name__ == "__main__":
    main()