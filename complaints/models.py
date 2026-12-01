from django.db import models
from django.core.validators import MaxLengthValidator
from django.urls import reverse
import uuid
import datetime


class Complaint(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
        ("rejected", "Rejected"),
    ]

    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    BUILDING_CHOICES = [
        ('Administrative Block', 'Administrative Block'),
        ('Computer Engineering Block', 'Computer Engineering Block'),
        ('Civil Block', 'Civil Block'),
        ('Mechanical Block', 'Mechanical Block'),
        ('Electronics Block', 'Electronics Block'),
        ('Library', 'Library'),
        ('Hostel', 'Hostel'),
        ('Cafeteria', 'Cafeteria'),
        ('Playground', 'Playground'),
        ('Parking Area', 'Parking Area'),
        ('Other', 'Other'),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    tracking_id = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        editable=False
    )
    student = models.ForeignKey(
        "users.Student",
        on_delete=models.CASCADE,
        db_column="student_id"
    )
    category = models.ForeignKey(
        "departments.Category",
        on_delete=models.RESTRICT,
        db_column="category_id"
    )
    department = models.ForeignKey(
        "departments.Department",
        on_delete=models.RESTRICT,
        db_column="department_id"
    )
    title = models.CharField(max_length=200, validators=[MaxLengthValidator(100)])
    description = models.TextField(validators=[MaxLengthValidator(1000)])
    image = models.ImageField(
        db_column='image_url',
        upload_to='complaints/',
        null=True,
        blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default="medium"
    )
    location = models.CharField(
        max_length=100,
        choices=BUILDING_CHOICES,
        default='Other'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "complaints"

    @property
    def status_badge_class(self):
        return {
            "pending": "bg-warning text-dark",
            "in_progress": "bg-primary",
            "resolved": "bg-success",
            "rejected": "bg-danger",
        }.get(self.status, "bg-secondary")

    @property
    def complaint_id(self):
        return self.tracking_id

    @property
    def submitted_at(self):
        return self.created_at

    def get_absolute_url(self):
        return reverse("teacher_dashboard:complaint_detail", args=[self.complaint_id])

    @property
    def remarks(self):
        latest = StatusHistory.objects.filter(complaint=self).order_by('-updated_at').first()
        return latest.remarks if latest else None

    def save(self, *args, **kwargs):
        if not self.tracking_id:
            current_year = datetime.datetime.now().year
            year_prefix = f"CMP-{current_year}-"
            
            last_complaint = Complaint.objects.filter(
                tracking_id__startswith=year_prefix
            ).order_by('tracking_id').last()
            
            if last_complaint:
                try:
                    last_seq = int(last_complaint.tracking_id.split('-')[-1])
                    new_seq = last_seq + 1
                except (ValueError, IndexError):
                    new_seq = 1
            else:
                new_seq = 1
                
            self.tracking_id = f"CMP-{current_year}-{new_seq:04d}"
            
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.tracking_id} - {self.title}"


class StatusHistory(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        db_column="complaint_id"
    )
    status = models.CharField(
        max_length=20,
        choices=Complaint.STATUS_CHOICES
    )
    remarks = models.TextField(null=True, blank=True)
    updated_by = models.ForeignKey(
        "users.Staff",
        on_delete=models.RESTRICT,
        db_column="updated_by"
    )
    updated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "status_history"

    def __str__(self):
        return f"History: {self.complaint.title} -> {self.get_status_display()}"


class IdentityRevealLog(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        db_column="complaint_id"
    )
    revealed_by = models.ForeignKey(
        "users.Staff",
        on_delete=models.RESTRICT,
        db_column="revealed_by"
    )
    reason = models.TextField()
    revealed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "identity_reveal_logs"

    def __str__(self):
        return f"Reveal: {self.complaint.title} by {self.revealed_by.name}"
