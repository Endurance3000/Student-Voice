from collections import Counter
from datetime import datetime
import csv

from django.http import HttpResponse
from django.db.models import Q
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from complaints.models import Complaint, IdentityRevealLog
from .forms import AccountCreateForm
from users.models import Staff


def _is_principal(request):
    if not request.user.is_authenticated or not request.user.is_active:
        return False
    staff_profile = getattr(request.user, "staff", None)
    return staff_profile is not None and staff_profile.role == "principal"


def _principal_redirect(request):
    if not request.user.is_authenticated or not request.user.is_active:
        return redirect("login")

    staff_profile = getattr(request.user, "staff", None)
    if staff_profile and staff_profile.role == "principal":
        return redirect("adminpanel:dashboard_home")
    if (
        staff_profile
        and staff_profile.role in Staff.DEPARTMENT_DASHBOARD_ROLES
        and staff_profile.department_id
    ):
        return redirect("teacher_dashboard:dashboard")
    return redirect("login")


def dashboard_home(request):
    if not _is_principal(request):
        return _principal_redirect(request)

    complaints = Complaint.objects.all()
    context = {
        "total": complaints.count(),
        "pending": complaints.filter(status="pending").count(),
        "in_progress": complaints.filter(status="in_progress").count(),
        "resolved": complaints.filter(status="resolved").count(),
    }
    return render(request, "adminpanel/dashboard_home.html", context)


def all_complaints(request):
    if not _is_principal(request):
        return _principal_redirect(request)

    search = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()
    sort_order = request.GET.get("sort", "newest").strip()

    complaints = Complaint.objects.select_related("student", "category", "department")
    if search:
        complaints = complaints.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(tracking_id__icontains=search)
        )
    if status_filter:
        complaints = complaints.filter(status=status_filter)

    complaints = complaints.order_by("created_at" if sort_order == "oldest" else "-created_at")

    context = {
        "complaints": complaints,
        "search": search,
        "status_filter": status_filter,
        "sort_order": sort_order,
    }
    return render(request, "adminpanel/all_complaints.html", context)


def analytics(request):
    if not _is_principal(request):
        return _principal_redirect(request)

    complaints = Complaint.objects.select_related("department", "category")
    total = complaints.count()

    status_counts = Counter(complaints.values_list("status", flat=True))
    department_counts = Counter(
        complaints.values_list("department__name", flat=True)
    )

    status_data = [
        {
            "status": status,
            "count": count,
            "percent": round((count / total) * 100) if total else 0,
        }
        for status, count in status_counts.items()
    ]
    department_data = [
        {
            "department": department,
            "count": count,
            "percent": round((count / total) * 100) if total else 0,
        }
        for department, count in department_counts.items()
    ]

    context = {
        "total": total,
        "status_data": status_data,
        "department_data": department_data,
    }
    return render(request, "adminpanel/analytics.html", context)


def user_management(request):
    if not _is_principal(request):
        return _principal_redirect(request)

    form = AccountCreateForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            user = form.save()
            messages.success(
                request,
                f"Created {form.cleaned_data['role']} account for {user.email}.",
            )
            return redirect("adminpanel:user_management")

    staff_rows = Staff.objects.select_related("user", "department").order_by("name")
    users = [
        {
            "name": staff.name,
            "email": staff.user.email or staff.user.username,
            "role": staff.get_role_display(),
            "status": "Active" if staff.user.is_active else "Inactive",
        }
        for staff in staff_rows
    ]
    return render(request, "adminpanel/user_management.html", {"users": users, "form": form})


def complaint_detail(request, complaint_id):
    if not _is_principal(request):
        return _principal_redirect(request)

    complaint = get_object_or_404(
        Complaint.objects.select_related("student__user", "student", "category", "department"),
        tracking_id=complaint_id,
    )
    is_revealed = IdentityRevealLog.objects.filter(complaint=complaint).exists()
    identity = None
    if is_revealed:
        identity = {
            "name": complaint.student.full_name,
            "email": complaint.student.college_email,
        }

    return render(
        request,
        "adminpanel/complaint_detail.html",
        {
            "complaint": complaint,
            "is_revealed": is_revealed,
            "identity": identity,
        },
    )


def reveal_identity(request, complaint_id):
    if not _is_principal(request):
        return _principal_redirect(request)

    complaint = get_object_or_404(
        Complaint.objects.select_related("student", "category", "department"),
        tracking_id=complaint_id,
    )

    if request.method == "POST":
        reason = request.POST.get("reason", "").strip()
        if len(reason) >= 20:
            IdentityRevealLog.objects.create(
                complaint=complaint,
                revealed_by=request.user.staff,
                reason=reason,
            )
            return redirect("adminpanel:complaint_detail", complaint_id=complaint_id)
        error = "Reason must be at least 20 characters."
        return render(
            request,
            "adminpanel/reveal_identity.html",
            {"complaint": complaint, "error": error},
        )

    return render(request, "adminpanel/reveal_identity.html", {"complaint": complaint})


def audit_log_view(request):
    if not _is_principal(request):
        return _principal_redirect(request)

    entries = IdentityRevealLog.objects.select_related("complaint", "revealed_by").order_by(
        "-revealed_at"
    )
    return render(request, "adminpanel/audit_log.html", {"entries": entries})


def reports(request):
    if not _is_principal(request):
        return _principal_redirect(request)

    complaints = Complaint.objects.select_related("category", "department")
    total = complaints.count()
    resolved = complaints.filter(status="resolved").count()
    pending = complaints.filter(status="pending").count()
    resolution_rate = round((resolved / total) * 100) if total else 0

    category_counts = Counter(complaints.values_list("category__name", flat=True))
    category_data = [
        {
            "category": category,
            "count": count,
            "percent": round((count / total) * 100) if total else 0,
        }
        for category, count in category_counts.items()
    ]

    context = {
        "total": total,
        "resolved": resolved,
        "pending": pending,
        "resolution_rate": resolution_rate,
        "category_data": category_data,
        "generated_on": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    return render(request, "adminpanel/reports.html", context)


def export_complaints_csv(request):
    if not _is_principal(request):
        return _principal_redirect(request)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="complaints_report.csv"'

    writer = csv.writer(response)
    writer.writerow(["ID", "Title", "Category", "Department", "Status", "Date"])
    for complaint in Complaint.objects.select_related("category", "department").all():
        writer.writerow([
            complaint.complaint_id,
            complaint.title,
            complaint.category.name,
            complaint.department.name,
            complaint.get_status_display(),
            complaint.created_at,
        ])

    return response