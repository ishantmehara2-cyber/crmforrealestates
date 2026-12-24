from django.shortcuts import render, redirect
from .models import RentalRenewal, RentalDocument
from .forms import RentalRenewalForm
from core.models import UserMaster,Company
from datetime import date
from datetime import date, timedelta
from django.utils import timezone
from dateutil.relativedelta import relativedelta  # pip install python-dateutil
from django.shortcuts import render, redirect, get_object_or_404
from utilities.google_drive import create_folder, upload_file,delete_file, extract_file_id
from django.conf import settings

from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.http import require_GET
from .models import RentalRenewal, RentalDocument, RentalComment
from django.views.decorators.http import require_POST



@require_GET
def rentals_json(request):
    """
    Returns upcoming rental renewals as JSON, in the shape expected by the
    n8n 'Rental Renewal Reminders' workflow:

    [
      {
        "id": 1,
        "property_name": "...",
        "tenant_name": "...",
        "tenant_mobile": "...",
        "owner_name": "...",
        "owner_mobile": "...",
        "end_date": "YYYY-MM-DD"
      },
      ...
    ]
    """
    # --- Simple bearer token check ---------------------------------------
    '''
    auth_header = request.headers.get("Authorization", "")
    expected_token = getattr(settings, "RENTAL_API_TOKEN", None)

    if not expected_token or auth_header != f"Bearer {expected_token}":
        return HttpResponseForbidden("Invalid or missing token")
    '''    

    # --- Query -------------------------------------------------------------
    today = date.today()
    # Buffer beyond your largest reminder day (currently 7) so this window
    # doesn't need to stay in sync with n8n's reminder_days list.
    window_end = today + timedelta(days=14)

    queryset = (
        RentalRenewal.objects
        .select_related("property")  # matches the `property` FK on the model
        .filter(end_date__gte=today, end_date__lte=window_end)
        .order_by("end_date")
    )

    data = [
        {
            "id": r.id,
            "property_name": r.property_display(),  # uses the model's own COALESCE logic
            "tenant_name": r.tenant_name,
            "tenant_mobile": r.tenant_mobile,
            "owner_name": r.owner_name,
            "owner_mobile": r.owner_mobile,
            "end_date": r.end_date.isoformat() if r.end_date else None,
        }
        for r in queryset
    ]

    return JsonResponse(data, safe=False)


# -----------------------------
# Get Logged User (Simple)
# -----------------------------
def get_logged_in_user(request):
    user_email = request.session.get('user_email')
    user_mobile = request.session.get('user_mobile')

    if user_email:
        return UserMaster.objects.filter(Email=user_email).first()

    if user_mobile:
        return UserMaster.objects.filter(MobileNo=user_mobile).first()

    return None


from core.tenant_utils import get_tenant_queryset

# -----------------------------
# RENTAL LIST
# -----------------------------
def rental_list(request):

    user = get_logged_in_user(request)
    if not user:
        return redirect('core:login')

    rentals = get_tenant_queryset(RentalRenewal.objects.all(), request).order_by("-end_date")

    if filter_type == "7":
        end_limit = today + timedelta(days=7)
        rentals = rentals.filter(end_date__range=(today, end_limit))

    elif filter_type == "30":
        end_limit = today + timedelta(days=30)
        rentals = rentals.filter(end_date__range=(today, end_limit))

    elif filter_type == "2m":
        end_limit = today + relativedelta(months=2)
        rentals = rentals.filter(end_date__range=(today, end_limit))

    elif filter_type == "3m":
        end_limit = today + relativedelta(months=3)
        rentals = rentals.filter(end_date__range=(today, end_limit))   
    elif filter_type == "active":
        rentals = rentals.filter(end_date__gte=today)

    elif filter_type == "expired":
        rentals = rentals.filter(end_date__lt=today)      
    
    for r in rentals:

        formatted_date = r.end_date.strftime('%d %b %Y')
        property_name = r.property_display()
        days_remaining = (r.end_date - today).days
        r.days_remaining = days_remaining        

        # =========================
        # TENANT MESSAGE
        # =========================
        r.tenant_message = (
            f"Dear {r.tenant_name},\n\n"
            f"Greetings from Trimurti Estates.\n\n"
            f"This is a friendly reminder that your lease agreement for\n"
            f"🏠 *{property_name}*\n"
            f"is scheduled to expire on *{formatted_date}*.\n\n"
            f"⏳ Remaining days: *{days_remaining} days*\n\n"            
            f"We would appreciate your confirmation regarding renewal "
            f"so that we can proceed with the necessary documentation "
            f"without any interruption.\n\n"
            f"Should you require any clarification, please feel free to contact us.\n\n"
            f"Warm regards,\n"
            f"Trimurti Estates Team"
        )

        # =========================
        # OWNER MESSAGE
        # =========================
        r.owner_message = (
            f"Dear {r.owner_name},\n\n"
            f"Greetings from Trimurti Estates.\n\n"
            f"The lease agreement for your property\n"
            f"🏠 *{property_name}*\n"
            f"(Tenant: {r.tenant_name}) is due to expire on *{formatted_date}*.\n\n"
            f"⏳ Remaining days: *{days_remaining} days*\n\n"                        
            f"Kindly advise whether you would like us to proceed "
            f"with renewal under the existing terms or implement "
            f"any revisions.\n\n"
            f"Upon receiving your confirmation, we will coordinate accordingly.\n\n"
            f"Best regards,\n"
            f"Trimurti Estates Team"
        )

        # =========================
        # AGENT MESSAGE
        # =========================
        r.agent_message = (
            f"Dear {r.agent},\n\n"
            f"This is to inform you that the lease agreement for\n"
            f"🏠 *{property_name}*\n"
            f"(Tenant: {r.tenant_name}) will expire on *{formatted_date}*.\n\n"
            f"⏳ Remaining days: *{days_remaining} days*\n\n"                        
            f"Kindly initiate the renewal coordination process "
            f"and update us on the status at the earliest.\n\n"
            f"Thank you for your continued support.\n\n"
            f"Regards,\n"
            f"Trimurti Estates Team"
        )
    # Attach comment history and latest comment to each rental
    for rental in rentals:
        rental.comment_history = list(
            rental.comments.select_related("commented_by").all()
        )

        rental.latest_comment = (
            rental.comment_history[0]
            if rental.comment_history else None
        )        
    
    return render(request, "rental/list.html", {
        "rentals": rentals,
        "user": user ,  # ✅ add this
        "today": today,
        "active_filter": filter_type        
    })

@require_POST
def rental_add_comment(request, pk):

    user = get_logged_in_user(request)

    if not user:
        return redirect('core:login')

    rental = get_object_or_404(RentalRenewal, pk=pk)

    comment_text = request.POST.get("comment", "").strip()

    if not comment_text:
        messages.error(request, "Please enter a comment.")
        return redirect("rental_list")

    RentalComment.objects.create(
        rental=rental,
        comment=comment_text,
        commented_by=user
    )

    messages.success(request, "Comment added successfully.")

    return redirect("rental_list")
    

# -----------------------------
# CREATE RENTAL
# -----------------------------
from utilities.google_drive import find_or_create_folder, upload_file_return_ids, delete_file

def rental_create(request):

    user = get_logged_in_user(request)
    if not user:
        return redirect('core:login')

    if request.method == "POST":

        form = RentalRenewalForm(request.POST)

        if form.is_valid():

            files = request.FILES.getlist("documents")

            # Validate sizes BEFORE creating anything in Drive/DB
            for file in files:
                if file.size > 1048576:
                    form.add_error(None, f"{file.name} exceeds 1 MB limit")
                    return render(request, "rental/create.html", {
                        "form": form,
                        "user": user
                    })

            rental = form.save()

            if files:
                folder_id = find_or_create_folder(
                    f"Rental_{rental.id}",
                    settings.GOOGLE_DRIVE_ROOT_FOLDER_ID
                )

                for file in files:
                    file_id, url = upload_file_return_ids(file, folder_id)

                    RentalDocument.objects.create(
                        rental=rental,
                        file_url=url,
                        file_name=file.name,
                        drive_file_id=file_id
                    )

            return redirect("rental_list")

    else:
        form = RentalRenewalForm()

    return render(request, "rental/create.html", {
        "form": form,
        "user": user
    })    

def rental_update(request, pk):

    user = get_logged_in_user(request)
    if not user:
        return redirect('core:login')

    rental = get_object_or_404(RentalRenewal, pk=pk)
    documents = rental.documents.all()  # <-- moved up so it's always available

    if request.method == "POST":

        form = RentalRenewalForm(request.POST, instance=rental)

        if form.is_valid():

            files = request.FILES.getlist("documents")

            # Validate sizes before making any changes
            for file in files:
                if file.size > 1048576:
                    form.add_error(None, f"{file.name} exceeds 1 MB limit")
                    return render(request, "rental/create.html", {
                        "form": form,
                        "documents": documents,
                        "rental": rental,
                        "is_edit": True,
                        "user": user
                    })

            rental = form.save()

            # -----------------------------
            # DELETE DOCUMENTS (DB + Drive)
            # -----------------------------
            delete_docs = request.POST.getlist("delete_docs")

            if delete_docs:
                docs_to_delete = RentalDocument.objects.filter(id__in=delete_docs)
                for doc in docs_to_delete:
                    if doc.drive_file_id:
                        try:
                            delete_file(doc.drive_file_id)
                        except Exception as e:
                            print(f"Drive delete failed for document {doc.id}: {e}")
                            # Continue with DB delete even if Drive delete fails
                docs_to_delete.delete()

            # -----------------------------
            # UPLOAD NEW FILES
            # -----------------------------
            if files:

                folder_id = find_or_create_folder(
                    f"Rental_{rental.id}",
                    settings.GOOGLE_DRIVE_ROOT_FOLDER_ID
                )

                for file in files:
                    file_id, url = upload_file_return_ids(file, folder_id)

                    RentalDocument.objects.create(
                        rental=rental,
                        file_url=url,
                        file_name=file.name,
                        drive_file_id=file_id
                    )

            return redirect("rental_list")

    else:
        form = RentalRenewalForm(instance=rental)
        print("FORM ERRORS:", form.errors)

    return render(request, "rental/create.html", {
        "form": form,
        "documents": documents,
        "rental": rental,
        "is_edit": True,
        "user": user
    })

from django.utils import timezone
from datetime import timedelta
from django.db.models import Count
from .models import RentalRenewal


def rental_dashboard(request):
    user = get_logged_in_user(request)
    if not user:
        return redirect('core:login')
        
    today = timezone.now().date()

    rentals = RentalRenewal.objects.all()

    total = rentals.count()
    active = rentals.filter(end_date__gte=today).count()
    expired = rentals.filter(end_date__lt=today).count()

    in_7 = rentals.filter(end_date__range=[today, today + timedelta(days=7)]).count()
    in_30 = rentals.filter(end_date__range=[today, today + timedelta(days=30)]).count()
    in_2m = rentals.filter(end_date__range=[today, today + timedelta(days=60)]).count()
    in_3m = rentals.filter(end_date__range=[today, today + timedelta(days=90)]).count()

    upcoming = rentals.filter(end_date__gte=today).order_by('end_date')[:10]

    context = {
        'total': total,
        'active': active,
        'expired': expired,
        'in_7': in_7,
        'in_30': in_30,
        'in_2m': in_2m,
        'in_3m': in_3m,
        'upcoming': upcoming,
        'today': today,
        'user': user   # ✅ add this
    }

    return render(request, 'rental/dashboard.html', context)    
    
    
import csv
import io
from datetime import datetime
from django.contrib import messages
from django.shortcuts import render, redirect


def rental_bulk_upload(request):
    user = get_logged_in_user(request)
    if not user:
        return redirect('core:login')

    if request.method == "POST":
        file = request.FILES.get("file")

        if not file:
            messages.error(request, "Please select a CSV file.")
            return redirect("rental_bulk_upload")

        if not file.name.endswith(".csv"):
            messages.error(request, "Only CSV files are supported.")
            return redirect("rental_bulk_upload")

        data = file.read().decode("utf-8")
        io_string = io.StringIO(data)
        reader = csv.DictReader(io_string)

        required_columns = [
            "manual_property_name",
            "tenant_name",
            "tenant_mobile",
            "owner_name",
            "owner_mobile",
            "start_date",
            "total_months",
            "agent_mobile",
            "remarks",
        ]

        if not all(col in reader.fieldnames for col in required_columns):
            messages.error(request, "CSV format is incorrect.")
            return redirect("rental_bulk_upload")

        valid_rows = []
        invalid_rows = []

        for idx, row in enumerate(reader, start=1):
            errors = []

            try:
                start_date = datetime.strptime(
                    row["start_date"], "%Y-%m-%d"
                ).date()
            except:
                errors.append("Invalid start_date format (YYYY-MM-DD required)")

            try:
                total_months = int(row["total_months"])
            except:
                errors.append("total_months must be a number")

            if not row["manual_property_name"]:
                errors.append("Property name missing")

            if not row["tenant_name"]:
                errors.append("Tenant name missing")

            if errors:
                invalid_rows.append({
                    "row": idx,
                    "errors": errors,
                    "data": row,
                })
            else:
                valid_rows.append({
                    "manual_property_name": row["manual_property_name"],
                    "tenant_name": row["tenant_name"],
                    "tenant_mobile": row["tenant_mobile"],
                    "owner_name": row["owner_name"],
                    "owner_mobile": row["owner_mobile"],
                    "start_date": row["start_date"],
                    "total_months": total_months,
                    "agent_mobile": row["agent_mobile"],
                    "remarks": row.get("remarks", ""),
                })

        request.session["bulk_valid"] = valid_rows

        return render(request, "rental/upload_preview.html", {
            "valid_rows": valid_rows,
            "invalid_rows": invalid_rows,
        })


    return render(request, "rental/upload.html",{
            'user': user   # ✅ add this
        })
    
from datetime import datetime
from django.contrib import messages
from django.shortcuts import redirect
from .models import RentalRenewal


def rental_bulk_confirm(request):
    valid_rows = request.session.get("bulk_valid", [])

    if not valid_rows:
        messages.error(request, "No valid data found.")
        return redirect("rental_bulk_upload")

    for row in valid_rows:
        start_date = datetime.strptime(
            row["start_date"], "%Y-%m-%d"
        ).date()

        RentalRenewal.objects.create(
            manual_property_name=row["manual_property_name"],
            tenant_name=row["tenant_name"],
            tenant_mobile=row["tenant_mobile"],
            owner_name=row["owner_name"],
            owner_mobile=row["owner_mobile"],
            start_date=start_date,
            total_months=row["total_months"],
            agent_mobile=row["agent_mobile"],
            remarks=row["remarks"],
        )

    request.session["bulk_valid"] = []
    messages.success(
        request,
        f"{len(valid_rows)} rental records uploaded successfully!"
    )

    return redirect("rental_list")

from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from core.models import Company

def agent_quick_create(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'error': 'Invalid request method.'}, status=405)

    user_id = request.session.get('user_id')  # match whatever key your login view sets
    user = get_logged_in_user(request)
    if not user_id:
        return JsonResponse({'success': False, 'error': 'Not authenticated.'}, status=401)

    current_user = UserMaster.objects.get(id=user_id)

    name = request.POST.get('CompanyName', '').strip()
    website = request.POST.get('CompanyWebsite', '').strip()
    sector = request.POST.get('CompanySector', '').strip()
    contact = request.POST.get('CompanyContactNo', '').strip()

    if not name:
        return JsonResponse({'success': False, 'error': 'Agent name is required.'}, status=400)

    if Company.objects.filter(CompanyName__iexact=name).exists():
        return JsonResponse({'success': False, 'error': 'An agent with this name already exists.'}, status=400)

    company = Company.objects.create(
        CompanyName=name,
        CompanyWebsite=website or None,
        CompanySector=sector or None,
        CompanyContactNo=contact or None,
        CreatedBy=current_user ,
        ModifiedBy=current_user,
    )

    return JsonResponse({'success': True, 'id': company.id, 'name': company.CompanyName})


def agent_mobile_lookup(request, agent_id):
    try:
        company = Company.objects.get(id=agent_id)
    except Company.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Agent not found.'}, status=404)

    return JsonResponse({
        'success': True,
        'mobile': company.CompanyContactNo or ''
    })