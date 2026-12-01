"""
signals.py — seeds the timeline automatically.

Complaint creation happens on the student-facing side of the project (out
of scope for this module), but the very first two timeline entries
("Complaint Submitted" / "Assigned to <department>") should exist the
moment a complaint is created, regardless of which view created it. A
post_save signal is the reliable place to do that instead of duplicating
the logic in every possible creation path.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.utils.text import Truncator

from .models import Complaint, ComplaintActivityLog, Notification


@receiver(post_save, sender=Complaint)
def log_complaint_created(sender, instance, created, **kwargs):
    if not created:
        return
    ComplaintActivityLog.objects.bulk_create(
        [
            ComplaintActivityLog(
                complaint=instance,
                action=ComplaintActivityLog.Action.SUBMITTED,
                description="Complaint submitted",
            ),
            ComplaintActivityLog(
                complaint=instance,
                action=ComplaintActivityLog.Action.ASSIGNED,
                description=f"Assigned to {instance.department.name}",
            ),
        ]
    )

    recipient_ids = list(
        get_user_model()
        .objects.filter(staff__department=instance.department)
        .values_list("pk", flat=True)
    )
    if not recipient_ids:
        return

    summary = Truncator(instance.description).chars(255, truncate="…")
    Notification.objects.bulk_create(
        [
            Notification(
                recipient_id=recipient_id,
                complaint=instance,
                complaint_title=instance.title,
                short_description=summary,
            )
            for recipient_id in recipient_ids
        ],
        ignore_conflicts=True,
    )
