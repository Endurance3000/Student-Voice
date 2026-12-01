from django.urls import path
from . import views

urlpatterns = [
    path("", views.complaint_list, name="complaint_list"),
    path("submit/", views.submit_complaint, name="submit_complaint"),
    path("history/", views.complaint_history, name="complaint_history"),
    path("notifications/clear/", views.clear_notifications, name="clear_notifications"),
    path("<str:complaint_id>/", views.complaint_detail, name="complaint_detail"),
]
