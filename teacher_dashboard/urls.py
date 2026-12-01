"""urls.py — Teacher Dashboard routes.

Wire this into the project's root urls.py, e.g.:

    path("teacher/", include("teacher_dashboard.urls")),
"""

from django.urls import path

from . import views

app_name = "teacher_dashboard"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("complaint/<str:complaint_id>/", views.complaint_detail, name="complaint_detail"),
    path("notifications/api/", views.notification_feed, name="notification_feed"),
    path(
        "notifications/<int:notification_id>/open/",
        views.notification_open,
        name="notification_open",
    ),
    path(
        "complaint/<str:complaint_id>/update-status/",
        views.update_status,
        name="update_status",
    ),
    path(
        "complaint/<str:complaint_id>/add-remark/",
        views.add_remark,
        name="add_remark",
    ),
    path(
        "complaint/<str:complaint_id>/forward/",
        views.forward_complaint,
        name="forward_complaint",
    ),
]
