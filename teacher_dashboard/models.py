from django.conf import settings
from django.db import models
from django.utils import timezone

from complaints.models import Complaint


class ComplaintImage(models.Model):
    """Additional images attached to a complaint (multiple allowed)."""

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="complaints/%Y/%m/images/")

    def __str__(self):
        return f"Image for {self.complaint.complaint_id}"


class ComplaintRemark(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="teacher_remarks")
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    remark_text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Remark on {self.complaint.complaint_id} at {self.created_at:%Y-%m-%d %H:%M}"


class ComplaintActivityLog(models.Model):
    class Action(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Complaint Submitted"
        ASSIGNED = "ASSIGNED", "Assigned to Department"
        STATUS_CHANGED = "STATUS_CHANGED", "Status Changed"
        REMARK_ADDED = "REMARK_ADDED", "Remark Added"
        FORWARDED = "FORWARDED", "Forwarded"

    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name="activity_logs")
    action = models.CharField(max_length=20, choices=Action.choices)
    description = models.CharField(max_length=255)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.complaint.complaint_id}: {self.description}"


class NotificationQuerySet(models.QuerySet):
    def for_recipient(self, user):
        return self.filter(recipient=user)

    def unread(self):
        return self.filter(read_at__isnull=True)


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    complaint_title = models.CharField(max_length=200)
    short_description = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(blank=True, null=True)

    objects = NotificationQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "complaint"],
                name="unique_notification_per_recipient_complaint",
            )
        ]
        indexes = [models.Index(fields=["recipient", "read_at", "created_at"])]

    def __str__(self):
        return f"{self.recipient} — {self.complaint_title}"

    @property
    def is_read(self):
        return self.read_at is not None

    def mark_as_read(self):
        if self.read_at is None:
            self.read_at = timezone.now()
            self.save(update_fields=["read_at"])
