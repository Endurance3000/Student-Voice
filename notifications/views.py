from django.shortcuts import render

from users.views import get_student_profile, student_required
from .models import Notification


@student_required
def notification_list(request):
    profile = get_student_profile(request.user)
    notifications = (
        Notification.objects.filter(student=profile)
        .select_related("complaint")
        .order_by("-created_at")
    )
    return render(
        request,
        "notifications/notification_list.html",
        {"notifications": notifications},
    )
