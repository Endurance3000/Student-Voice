"""Seed a small, merge-compatible demo dataset for local testing."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from complaints.models import Complaint
from departments.models import Category, Department
from teacher_dashboard.models import ComplaintImage
from users.models import Staff, Student


class Command(BaseCommand):
    help = "Reset demo data and create a small set of staff and complaints."

    def handle(self, *args, **options):
        User = get_user_model()

        with transaction.atomic():
            ComplaintImage.objects.all().delete()
            Complaint.objects.all().delete()
            Student.objects.all().delete()
            Staff.objects.all().delete()
            Category.objects.all().delete()
            Department.objects.all().delete()
            User.objects.all().delete()

            computer_dept = Department.objects.create(name="Computer Engineering Department")
            library_dept = Department.objects.create(name="Library")
            computer_cat = Category.objects.create(name="Computer", department=computer_dept)
            library_cat = Category.objects.create(name="Library", department=library_dept)

            principal_user = User.objects.create_user(
                username="principal@khec.edu.np",
                email="principal@khec.edu.np",
                password="Principal@2026",
            )
            Staff.objects.create(
                user=principal_user,
                name="Principal",
                role="principal",
                department=None,
            )

            staff_user = User.objects.create_user(
                username="nirjala@khec.edu.np",
                email="nirjala@khec.edu.np",
                password="Nirjala@2026",
            )
            Staff.objects.create(
                user=staff_user,
                name="Nirjala Shrestha",
                role="teacher",
                department=computer_dept,
            )

            student_user = User.objects.create_user(
                username="student@college.edu",
                email="student@college.edu",
                password="Student@2026",
            )
            student = Student.objects.create(
                user=student_user,
                college_email="student@college.edu",
                full_name="Demo Student",
            )

            Complaint.objects.create(
                student=student,
                category=computer_cat,
                department=computer_dept,
                title="Broken Ceiling Fan in Classroom C-204",
                description="The ceiling fan in Classroom C-204 is noisy and stops rotating after a few minutes.",
                location="Computer Engineering Block",
                status="pending",
            )
            Complaint.objects.create(
                student=student,
                category=library_cat,
                department=library_dept,
                title="Wi-Fi drops every evening in library",
                description="Library Wi-Fi becomes unstable after 6 PM every day.",
                location="Library",
                status="in_progress",
            )

        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write("  Login:    nirjala@khec.edu.np")
        self.stdout.write("  Password: Nirjala@2026")
        self.stdout.write("  Visit:    /teacher/  (after logging in at /accounts/login/)")
