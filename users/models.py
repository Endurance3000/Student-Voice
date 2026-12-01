from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid


class User(AbstractUser):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    class Meta:
        db_table = "auth_user"


class Student(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="id"
    )
    college_email = models.EmailField(max_length=150, unique=True)
    full_name = models.CharField(max_length=150)
    password_hash = models.CharField(max_length=255, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "students"

    def __str__(self):
        return self.full_name


class Staff(models.Model):
    ROLE_CHOICES = [
        ("teacher", "Teacher"),
        ("hod", "HOD"),
        ("staff", "Staff"),
        ("admin", "Admin"),
        ("principal", "Principal"),
    ]
    DEPARTMENT_DASHBOARD_ROLES = frozenset({"teacher", "hod", "staff", "admin"})

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="id"
    )
    name = models.CharField(max_length=150)
    #email = models.EmailField(max_length=150, unique=True)
    role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    department = models.ForeignKey(
        "departments.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="department_id"
    )

    class Meta:
        db_table = "staff"

    def __str__(self):
        return f"{self.name} ({self.get_role_display()})"
