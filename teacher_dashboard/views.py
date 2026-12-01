from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.dateformat import format as date_format
from django.utils.text import Truncator
from django.views.decorators.http import require_GET

from complaints.models import Complaint, StatusHistory
from notifications.models import Notification as StudentNotification

from .decorators import teacher_required
from .forms import (
    DashboardFilterForm,
    ForwardComplaintForm,
    RemarkForm,
    StaffAuthenticationForm,
    StatusUpdateForm,
)
from .models import ComplaintActivityLog, ComplaintRemark, Notification


class StaffLoginView(LoginView):
    authentication_form = StaffAuthenticationForm
    template_name = "registration/login.html"
    next_page = "/teacher/"


def get_staff_department(request):
    profile = getattr(request.user, "staff", None)
    return profile.department if profile else None


get_teacher_department = get_staff_department


def get_notification_context(user, limit=5):
    if not user.is_authenticated or not hasattr(user, "staff"):
        return {
            "notification_unread_count": 0,
            "recent_notifications": [],
        }

    notifications = Notification.objects.for_recipient(user).select_related("complaint")
    return {
        "notification_unread_count": notifications.unread().count(),
        "recent_notifications": list(notifications[:limit]),
    }


# ---------------------------------------------------------------------------
# 1. Dashboard
# ---------------------------------------------------------------------------
@teacher_required
def dashboard(request):
    department = get_staff_department(request)

    # Card counts always reflect the full department queue, independent of
    # whatever search/status/sort filters are currently applied below.
    dept_complaints = Complaint.objects.filter(department=department).select_related(
        "student__user", "category", "department"
    )
    counts = {
        "total": dept_complaints.count(),
        "pending": dept_complaints.filter(status="pending").count(),
        "in_progress": dept_complaints.filter(status="in_progress").count(),
        "resolved": dept_complaints.filter(status="resolved").count(),
        "forwarded": 0,
    }

    filter_form = DashboardFilterForm(request.GET or None)
    complaints = dept_complaints

    if filter_form.is_valid():
        query = filter_form.cleaned_data.get("q")
        status = filter_form.cleaned_data.get("status")
        sort = filter_form.cleaned_data.get("sort") or "-created_at"

        if query:
            complaints = complaints.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(tracking_id__icontains=query)
            )
        if status:
            complaints = complaints.filter(status=status)
        complaints = complaints.order_by(sort)
    else:
        complaints = complaints.order_by("-created_at")

    paginator = Paginator(complaints, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Safely derive a human-readable department label; if the stored value
    # isn't present, fall back to a readable placeholder.
    try:
        department_label = department.name
    except Exception:
        department_label = "Unassigned"

    context = {
        "counts": counts,
        "filter_form": filter_form,
        "page_obj": page_obj,
        "department_label": department_label,
        "has_complaints": dept_complaints.exists(),
    }
    context.update(get_notification_context(request.user))
    return render(request, "teacher_dashboard/dashboard.html", context)


# ---------------------------------------------------------------------------
# 2. Complaint Detail (+ forms for sections 3, 4, 5, 6)
# ---------------------------------------------------------------------------
@teacher_required
def complaint_detail(request, complaint_id):
    department = get_staff_department(request)
    complaint = get_object_or_404(
        Complaint.objects.select_related("student__user", "category", "department"),
        tracking_id=complaint_id,
        department=department,
    )

    context = {
        "complaint": complaint,
        "status_form": StatusUpdateForm(instance=complaint),
        "remark_form": RemarkForm(),
        "forward_form": ForwardComplaintForm(current_department=department),
        "remarks": complaint.teacher_remarks.select_related("teacher").all(),
        "timeline": complaint.activity_logs.select_related("actor").all(),
    }
    context.update(get_notification_context(request.user))
    return render(request, "teacher_dashboard/complaint_detail.html", context)


@teacher_required
@require_GET
def notification_feed(request):
    notifications = Notification.objects.for_recipient(request.user).select_related(
        "complaint"
    )
    payload = [
        {
            "id": notification.id,
            "complaint_id": notification.complaint.complaint_id,
            "complaint_title": notification.complaint_title,
            "short_description": notification.short_description,
            "complaint_department": notification.complaint.department.name,
            "received_at_display": date_format(
                timezone.localtime(notification.created_at), "d M Y, h:i A"
            ),
            "is_read": notification.is_read,
            "open_url": reverse("teacher_dashboard:notification_open", args=[notification.id]),
        }
        for notification in notifications[:5]
    ]
    return JsonResponse(
        {
            "unread_count": notifications.unread().count(),
            "notifications": payload,
        }
    )


@teacher_required
@require_GET
def notification_open(request, notification_id):
    notification = get_object_or_404(
        Notification.objects.select_related("complaint"),
        pk=notification_id,
        recipient=request.user,
    )
    notification.mark_as_read()
    return redirect("teacher_dashboard:complaint_detail", complaint_id=notification.complaint.complaint_id)


# ---------------------------------------------------------------------------
# 3. Update Status
# ---------------------------------------------------------------------------
@teacher_required
def update_status(request, complaint_id):
    department = get_staff_department(request)
    complaint = get_object_or_404(
        Complaint.objects.select_related("student__user", "category", "department"),
        tracking_id=complaint_id,
        department=department,
    )

    if request.method != "POST":
        return redirect("teacher_dashboard:complaint_detail", complaint_id=complaint_id)

    # Captured *before* binding the form: ModelForm.is_valid() mutates the
    # bound instance in place during full_clean(), so reading .status after
    # that point would already reflect the new value, not the old one.
    old_status = complaint.status
    form = StatusUpdateForm(request.POST, instance=complaint)
    if form.is_valid():
        updated = form.save()
        if old_status != updated.status:
            StatusHistory.objects.create(
                complaint=updated,
                status=updated.status,
                updated_by=request.user.staff,
            )
            ComplaintActivityLog.objects.create(
                complaint=updated,
                action=ComplaintActivityLog.Action.STATUS_CHANGED,
                description=f"Status changed to {updated.get_status_display()}",
                actor=request.user,
            )
            StudentNotification.objects.create(
                student=updated.student,
                complaint=updated,
                message=f"Your complaint {updated.complaint_id} status changed to {updated.get_status_display()}.",
            )
        messages.success(request, "Complaint status updated successfully.")
    else:
        messages.error(request, "Couldn't update status — please pick a valid option.")

    return redirect("teacher_dashboard:complaint_detail", complaint_id=complaint_id)


# ---------------------------------------------------------------------------
# 4. Add Remarks
# ---------------------------------------------------------------------------
@teacher_required
def add_remark(request, complaint_id):
    department = get_staff_department(request)
    complaint = get_object_or_404(
        Complaint.objects.select_related("student__user", "category", "department"),
        tracking_id=complaint_id,
        department=department,
    )

    if request.method != "POST":
        return redirect("teacher_dashboard:complaint_detail", complaint_id=complaint_id)

    form = RemarkForm(request.POST)
    if form.is_valid():
        text = form.cleaned_data.get("remark_text", "")
        if text and text.strip():
            remark = form.save(commit=False)
            remark.complaint = complaint
            remark.teacher = request.user
            remark.save()

            ComplaintActivityLog.objects.create(
                complaint=complaint,
                action=ComplaintActivityLog.Action.REMARK_ADDED,
                description="Teacher added a remark",
                actor=request.user,
            )
            StudentNotification.objects.create(
                student=complaint.student,
                complaint=complaint,
                message=f"A new remark was added to complaint {complaint.complaint_id}.",
            )
            messages.success(request, "Remark saved.")
        else:
            # User chose not to add a remark — that's allowed.
            messages.info(request, "No remark added.")
    else:
        messages.error(request, "Remark couldn't be saved — please try again.")

    return redirect("teacher_dashboard:complaint_detail", complaint_id=complaint_id)


# ---------------------------------------------------------------------------
# 5. Forward Complaint
# ---------------------------------------------------------------------------
@teacher_required
def forward_complaint(request, complaint_id):
    department = get_staff_department(request)
    complaint = get_object_or_404(
        Complaint.objects.select_related("student__user", "category", "department"),
        tracking_id=complaint_id,
        department=department,
    )

    if request.method != "POST":
        return redirect("teacher_dashboard:complaint_detail", complaint_id=complaint_id)

    form = ForwardComplaintForm(request.POST, current_department=department)
    if form.is_valid():
        old_department_label = complaint.department.name
        new_department = form.cleaned_data["department"]

        complaint.department = new_department
        complaint.save(update_fields=["department", "updated_at"])

        ComplaintActivityLog.objects.create(
            complaint=complaint,
            action=ComplaintActivityLog.Action.FORWARDED,
            description=f"Forwarded from {old_department_label} to {complaint.department.name}",
            actor=request.user,
        )
        StudentNotification.objects.create(
            student=complaint.student,
            complaint=complaint,
            message=f"Your complaint {complaint.complaint_id} was forwarded to {complaint.department.name}.",
        )
        short_description = Truncator(
            f"Forwarded from {old_department_label} to {new_department.name}. "
            f"{complaint.description}"
        ).chars(255, truncate="…")
        recipient_ids = (
            get_user_model()
            .objects.filter(
                is_active=True,
                staff__department=new_department,
            )
            .exclude(staff__role="principal")
            .values_list("pk", flat=True)
        )
        for recipient_id in recipient_ids:
            Notification.objects.update_or_create(
                recipient_id=recipient_id,
                complaint=complaint,
                defaults={
                    "complaint_title": complaint.title,
                    "short_description": short_description,
                    "read_at": None,
                },
            )
        messages.success(
            request,
            f"Complaint forwarded to {complaint.department.name}.",
        )
        # It's no longer in this teacher's department, so send them back to
        # the dashboard rather than a detail page they can no longer see.
        return redirect("teacher_dashboard:dashboard")

    messages.error(request, "Couldn't forward the complaint — please choose a department.")
    return redirect("teacher_dashboard:complaint_detail", complaint_id=complaint_id)
