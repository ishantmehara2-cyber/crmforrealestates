import logging
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction, models
from django.utils.text import slugify

from core.models import (
    Company, UserMaster, AlphaData, DirectEnquiry,
    Assignment, Property
)
from rental.models import RentalRenewal
from dashboard.models import DashboardStats

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Safely backfills company_id and is_test flags for multi-tenancy isolation."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulate backfill operations without committing database writes.'
        )
        parser.add_argument(
            '--company-id',
            type=int,
            help='Restrict backfill processing to a specific company ID.'
        )
        parser.add_argument(
            '--include-test-data',
            action='store_true',
            help='Include test records in backfill processing (default: False).'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Output detailed record-level audit logging.'
        )
        parser.add_argument(
            '--expected-rental-count',
            type=int,
            default=288,
            help='Expected count of RentalRenewal records for verification (default: 288).'
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        target_company_id = options.get('company_id')
        include_test_data = options['include_test_data']
        verbose = options['verbose']
        expected_rental_count = options['expected_rental_count']

        self.stdout.write(self.style.MIGRATE_HEADING("=== STARTING MULTI-TENANCY BACKFILL ==="))
        if dry_run:
            self.stdout.write(self.style.WARNING("=== RUNNING IN DRY-RUN MODE (NO WRITES) ==="))

        # Validate target_company_id if provided
        if target_company_id and not Company.objects.filter(id=target_company_id).exists():
            raise CommandError(f"Target company ID {target_company_id} does not exist!")

        # Wrap in atomic transaction
        try:
            with transaction.atomic():
                stats = self._execute_backfill(
                    dry_run=dry_run,
                    target_company_id=target_company_id,
                    include_test_data=include_test_data,
                    verbose=verbose,
                    expected_rental_count=expected_rental_count
                )

                if dry_run:
                    # Explicitly rollback in dry-run mode
                    transaction.set_rollback(True)
                    self.stdout.write(self.style.WARNING("\n=== DRY-RUN COMPLETE: TRANSACTION ROLLED BACK ==="))
                else:
                    self.stdout.write(self.style.SUCCESS("\n=== BACKFILL COMPLETE: TRANSACTION COMMITTED ==="))

                self._print_summary(stats)

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"\nBACKFILL FAILED: {str(e)}"))
            raise CommandError(f"Backfill execution failed: {str(e)}")

    def _execute_backfill(self, dry_run, target_company_id, include_test_data, verbose, expected_rental_count):
        stats = {
            'companies_updated': 0,
            'users_updated': 0,
            'system_users_protected': 0,
            'rentals_examined': 0,
            'rentals_updated': 0,
            'alphadata_examined': 0,
            'alphadata_updated': 0,
            'alphadata_test_flagged': 0,
            'alphadata_skipped': 0,
            'directenquiries_examined': 0,
            'directenquiries_updated': 0,
            'directenquiries_test_flagged': 0,
            'directenquiries_skipped': 0,
            'assignments_examined': 0,
            'assignments_updated': 0,
            'assignments_skipped_conflict': 0,
            'dashboard_stats_updated': 0,
            'unresolved_records': 0
        }

        # ---------------------------------------------------------------------
        # 1. Company Subdomains Backfill
        # ---------------------------------------------------------------------
        self.stdout.write(self.style.MIGRATE_LABEL("\n--- 1. Company Subdomains ---"))
        subdomain_map = {
            1: 'koltepatil',
            2: 'lodha',
            3: 'trimurti',
            4: 'brijesh'
        }

        for cid, slug in subdomain_map.items():
            if target_company_id and cid != target_company_id:
                continue
            try:
                comp = Company.objects.get(id=cid)
                if cid == 4:
                    # Company 4 is dormant - ensure inactive
                    comp.IsActive = False
                    if not comp.subdomain:
                        comp.subdomain = 'brijesh'
                    comp.save()
                    if verbose:
                        self.stdout.write(f"Company 4 (Brijesh Kumar) set dormant/inactive.")
                else:
                    if comp.subdomain != slug:
                        comp.subdomain = slug
                        comp.save()
                        stats['companies_updated'] += 1
                        if verbose:
                            self.stdout.write(f"Company {cid} ({comp.CompanyName}) subdomain set to '{slug}'.")
            except Company.DoesNotExist:
                if verbose:
                    self.stdout.write(self.style.WARNING(f"Company ID {cid} not found in database."))

        # ---------------------------------------------------------------------
        # 2. UserMaster Tenant Mapping & System User Protection
        # ---------------------------------------------------------------------
        self.stdout.write(self.style.MIGRATE_LABEL("\n--- 2. UserMaster Tenant Mapping ---"))
        # System accounts MUST remain company_id = NULL
        system_user_ids = [2, 8]  # User 2: Super Admin, User 8: API Ingest Service

        system_users = UserMaster.objects.filter(id__in=system_user_ids)
        for su in system_users:
            if su.company is not None:
                # Force reset system accounts to NULL if incorrectly assigned
                su.company = None
                su.save()
            stats['system_users_protected'] += 1
            if verbose:
                self.stdout.write(f"System User {su.id} ({su.UserName}) protected with company=NULL.")

        # Map Tenant Staff users
        user_company_map = {
            1: 3,  # Manager -> Company 3
            3: 1,  # Medha -> Company 1 (Kolte-Patil)
            4: 3,  # Admin (CEO) -> Company 3
            5: 3,  # sales1 -> Company 3
            6: 3,  # ravi -> Company 3
            7: 3   # sales2 -> Company 3
        }

        for uid, cid in user_company_map.items():
            if target_company_id and cid != target_company_id:
                continue
            try:
                user = UserMaster.objects.get(id=uid)
                if user.company_id != cid:
                    # Protect existing non-null company if already explicitly set to a different valid company
                    if user.company_id is None:
                        user.company_id = cid
                        user.save()
                        stats['users_updated'] += 1
                        if verbose:
                            self.stdout.write(f"User {uid} ({user.UserName}) assigned to Company {cid}.")
            except UserMaster.DoesNotExist:
                pass

        # ---------------------------------------------------------------------
        # 3. RentalRenewal Backfill
        # ---------------------------------------------------------------------
        self.stdout.write(self.style.MIGRATE_LABEL("\n--- 3. RentalRenewal Backfill ---"))
        rentals_qs = RentalRenewal.objects.all()
        rental_count = rentals_qs.count()
        stats['rentals_examined'] = rental_count

        # Safety Check: Verify exact expected count before updating
        if expected_rental_count is not None and rental_count > 0 and rental_count != expected_rental_count:
            msg = f"RentalRenewal record count discrepancy! Expected {expected_rental_count}, found {rental_count}."
            self.stdout.write(self.style.ERROR(msg))
            raise CommandError(msg)

        if not target_company_id or target_company_id == 3:
            # Set company_id = 3 for Trimurti-managed rental records, PRESERVING agent_id
            for r in rentals_qs:
                if r.company_id != 3:
                    r.company_id = 3
                    # CRITICAL: Do NOT alter agent_id!
                    r.save(update_fields=['company'])
                    stats['rentals_updated'] += 1

        self.stdout.write(f"Verified {rental_count} RentalRenewal records (company_id=3, agent_id preserved).")

        # ---------------------------------------------------------------------
        # 4. AlphaData (Lead) Backfill & Test Data Flagging
        # ---------------------------------------------------------------------
        self.stdout.write(self.style.MIGRATE_LABEL("\n--- 4. AlphaData Backfill & Test Flagging ---"))
        alphadata_test_ids = [14, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25, 26, 32]

        for alpha in AlphaData.objects.all():
            stats['alphadata_examined'] += 1

            # Check test flag
            if alpha.id in alphadata_test_ids:
                if not alpha.is_test:
                    alpha.is_test = True
                    alpha.save(update_fields=['is_test'])
                    stats['alphadata_test_flagged'] += 1
                    if verbose:
                        self.stdout.write(f"AlphaData ID {alpha.id} ({alpha.customer_name}) flagged as is_test=True.")

            # Backfill company_id ONLY if currently NULL
            if alpha.company_id is None:
                if alpha.is_test and not include_test_data:
                    # Skip assigning test records to Company 3 unless include-test-data is passed
                    stats['alphadata_skipped'] += 1
                    stats['unresolved_records'] += 1
                    continue

                # Evidence-based company resolution
                resolved_cid = self._resolve_alphadata_company(alpha)
                if resolved_cid:
                    if not target_company_id or target_company_id == resolved_cid:
                        alpha.company_id = resolved_cid
                        alpha.save(update_fields=['company'])
                        stats['alphadata_updated'] += 1
                        if verbose:
                            self.stdout.write(f"AlphaData ID {alpha.id} assigned to Company {resolved_cid}.")
                else:
                    stats['alphadata_skipped'] += 1
                    stats['unresolved_records'] += 1

        # ---------------------------------------------------------------------
        # 5. DirectEnquiry Backfill & Test Flagging
        # ---------------------------------------------------------------------
        self.stdout.write(self.style.MIGRATE_LABEL("\n--- 5. DirectEnquiry Backfill & Test Flagging ---"))
        directenquiry_test_ids = [9, 11, 12, 17, 18, 19, 20, 21, 22, 23, 24, 32, 33, 34, 35, 36, 37]

        for enq in DirectEnquiry.objects.all():
            stats['directenquiries_examined'] += 1

            if enq.id in directenquiry_test_ids:
                if not enq.is_test:
                    enq.is_test = True
                    enq.save(update_fields=['is_test'])
                    stats['directenquiries_test_flagged'] += 1
                    if verbose:
                        self.stdout.write(f"DirectEnquiry ID {enq.id} ({enq.customer_name}) flagged as is_test=True.")

            if enq.company_id is None:
                if enq.is_test and not include_test_data:
                    stats['directenquiries_skipped'] += 1
                    stats['unresolved_records'] += 1
                    continue

                resolved_cid = self._resolve_directenquiry_company(enq)
                if resolved_cid:
                    if not target_company_id or target_company_id == resolved_cid:
                        enq.company_id = resolved_cid
                        enq.save(update_fields=['company'])
                        stats['directenquiries_updated'] += 1
                        if verbose:
                            self.stdout.write(f"DirectEnquiry ID {enq.id} assigned to Company {resolved_cid}.")
                else:
                    stats['directenquiries_skipped'] += 1
                    stats['unresolved_records'] += 1

        # ---------------------------------------------------------------------
        # 6. Assignment Tenant Backfill
        # ---------------------------------------------------------------------
        self.stdout.write(self.style.MIGRATE_LABEL("\n--- 6. Assignment Backfill ---"))
        for asg in Assignment.objects.all():
            stats['assignments_examined'] += 1
            if asg.company_id is None:
                alpha_cid = asg.alpha_data.company_id if asg.alpha_data else None
                user_cid = asg.assign_to.company_id if asg.assign_to else None

                # Detect cross-tenant conflicts
                if alpha_cid and user_cid and alpha_cid != user_cid:
                    stats['assignments_skipped_conflict'] += 1
                    if verbose:
                        self.stdout.write(self.style.WARNING(f"Assignment ID {asg.id} CROSS-TENANT CONFLICT: AlphaData Company {alpha_cid} vs User Company {user_cid}. Skipped."))
                    continue

                target_cid = alpha_cid or user_cid
                if target_cid:
                    if not target_company_id or target_company_id == target_cid:
                        asg.company_id = target_cid
                        asg.save(update_fields=['company'])
                        stats['assignments_updated'] += 1

        # ---------------------------------------------------------------------
        # 7. DashboardStats Tenant Backfill
        # ---------------------------------------------------------------------
        self.stdout.write(self.style.MIGRATE_LABEL("\n--- 7. DashboardStats Backfill ---"))
        for ds in DashboardStats.objects.filter(company__isnull=True):
            if not target_company_id or target_company_id == 3:
                ds.company_id = 3
                ds.save(update_fields=['company'])
                stats['dashboard_stats_updated'] += 1

        return stats

    def _resolve_alphadata_company(self, alpha):
        # 1. Check linked property
        if alpha.property and alpha.property.company_id:
            return alpha.property.company_id
        # 2. Check matching direct enquiry
        if alpha.customer_mobile:
            matching_enq = DirectEnquiry.objects.filter(
                customer_mobile=alpha.customer_mobile,
                company__isnull=False
            ).first()
            if matching_enq:
                return matching_enq.company_id
        # 3. Check creator user company
        if alpha.CreatedBy and alpha.CreatedBy.company_id:
            return alpha.CreatedBy.company_id
        return None

    def _resolve_directenquiry_company(self, enq):
        # 1. Check linked property
        if enq.property_field and enq.property_field.company_id:
            return enq.property_field.company_id
        # 2. Check matching alphadata
        if enq.customer_mobile:
            matching_alpha = AlphaData.objects.filter(
                customer_mobile=enq.customer_mobile,
                company__isnull=False
            ).first()
            if matching_alpha:
                return matching_alpha.company_id
        # 3. Check creator user company
        if enq.CreatedBy and enq.CreatedBy.company_id:
            return enq.CreatedBy.company_id
        return None

    def _print_summary(self, stats):
        self.stdout.write(self.style.MIGRATE_HEADING("\n=== BACKFILL EXECUTION SUMMARY ==="))
        self.stdout.write(f"Companies Subdomains Updated : {stats['companies_updated']}")
        self.stdout.write(f"Users Assigned to Tenant     : {stats['users_updated']}")
        self.stdout.write(f"System Accounts Protected   : {stats['system_users_protected']}")
        self.stdout.write(f"RentalRenewals Verified/Set : {stats['rentals_updated']} (Total examined: {stats['rentals_examined']})")
        self.stdout.write(f"AlphaData Leads Updated      : {stats['alphadata_updated']} (Test flagged: {stats['alphadata_test_flagged']}, Skipped: {stats['alphadata_skipped']})")
        self.stdout.write(f"DirectEnquiries Updated      : {stats['directenquiries_updated']} (Test flagged: {stats['directenquiries_test_flagged']}, Skipped: {stats['directenquiries_skipped']})")
        self.stdout.write(f"Assignments Scoped to Tenant : {stats['assignments_updated']} (Skipped conflicts: {stats['assignments_skipped_conflict']})")
        self.stdout.write(f"DashboardStats Scoped        : {stats['dashboard_stats_updated']}")
        self.stdout.write(f"Total Unresolved Records     : {stats['unresolved_records']}")
