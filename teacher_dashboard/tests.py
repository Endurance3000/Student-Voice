from django.test import TestCase
from django.urls import reverse

from complaints.models import Complaint, StatusHistory
from departments.models import Category, Department
from notifications.models import Notification as StudentNotification
from teacher_dashboard.models import (
    ComplaintActivityLog,
    ComplaintRemark,
    Notification as StaffNotification,
)
from users.models import Staff, Student, User


class TeacherDashboardIntegrationTests(TestCase):
    def _create_staff(self, email, name, role, department, is_active=True, password="staffpass"):
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            is_active=is_active,
        )
        staff = Staff.objects.create(
            user=user,
            name=name,
            role=role,
            department=department,
        )
        return user, staff

    def setUp(self):
        self.department = Department.objects.create(name="Computer Engineering Department", building="Block A")
        self.category = Category.objects.create(name="Computer", department=self.department)
        self.destination_department = Department.objects.create(
            name="Electronics Department",
            building="Block B",
        )

        self.staff_user, self.staff_profile = self._create_staff(
            "nirjala@college.edu",
            "Nirjala Shrestha",
            "teacher",
            self.department,
            password="teacherpass",
        )
        self.original_department_user, _ = self._create_staff(
            "original-staff@college.edu",
            "Original Department Staff",
            "staff",
            self.department,
        )
        self.destination_staff = {}
        for role in ("teacher", "hod", "staff", "admin", "principal"):
            user, _ = self._create_staff(
                f"destination-{role}@college.edu",
                f"Destination {role.title()}",
                role,
                self.destination_department,
            )
            self.destination_staff[role] = user
        self.inactive_destination_user, _ = self._create_staff(
            "inactive-destination@college.edu",
            "Inactive Destination Staff",
            "teacher",
            self.destination_department,
            is_active=False,
        )

        self.student_user = User.objects.create_user(
            username="student@college.edu",
            email="student@college.edu",
            password="studentpass",
        )
        self.student = Student.objects.create(
            user=self.student_user,
            college_email="student@college.edu",
            full_name="Demo Student",
        )

        self.complaint = Complaint.objects.create(
            student=self.student,
            category=self.category,
            department=self.department,
            title="Projector not working",
            description="The classroom projector stopped working this morning.",
            location="Computer Engineering Block",
        )

    def _login_staff(self):
        response = self.client.post(
            reverse("staff_login"),
            {
                "username": "nirjala@college.edu",
                "password": "teacherpass",
                "department": self.department.pk,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Department Complaints")

    def test_dashboard_shows_canonical_complaint(self):
        self._login_staff()

        response = self.client.get(reverse("teacher_dashboard:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.complaint.title)
        self.assertContains(response, self.complaint.complaint_id)

    def test_staff_login_rejects_wrong_department(self):
        response = self.client.post(
            reverse("staff_login"),
            {
                "username": "nirjala@college.edu",
                "password": "teacherpass",
                "department": self.destination_department.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_login_rejects_duplicate_emails(self):
        User.objects.create_user(
            username="duplicate-teacher",
            email=self.staff_user.email,
            password="teacherpass",
        )

        response = self.client.post(
            reverse("staff_login"),
            {
                "username": self.staff_user.email,
                "password": "teacherpass",
                "department": self.department.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_login_rejects_wrong_password(self):
        response = self.client.post(
            reverse("staff_login"),
            {
                "username": "nirjala@college.edu",
                "password": "wrongpass",
                "department": self.department.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_login_rejects_inactive_staff(self):
        self.staff_user.is_active = False
        self.staff_user.save(update_fields=["is_active"])

        response = self.client.post(
            reverse("staff_login"),
            {
                "username": "nirjala@college.edu",
                "password": "teacherpass",
                "department": self.department.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_student_cannot_use_department_staff_login(self):
        response = self.client.post(
            reverse("staff_login"),
            {
                "username": "student@college.edu",
                "password": "studentpass",
                "department": self.department.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_staff_without_department_cannot_use_department_login(self):
        user, _ = self._create_staff(
            "unassigned@college.edu",
            "Unassigned Teacher",
            "teacher",
            None,
        )

        response = self.client.post(
            reverse("staff_login"),
            {
                "username": user.email,
                "password": "staffpass",
                "department": self.department.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_principal_cannot_use_department_staff_login(self):
        principal_user, _ = self._create_staff(
            "principal@college.edu",
            "Principal",
            "principal",
            self.department,
        )

        response = self.client.post(
            reverse("staff_login"),
            {
                "username": principal_user.email,
                "password": "staffpass",
                "department": self.department.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_department_staff_roles_can_access_dashboard(self):
        for role in ("hod", "staff", "admin"):
            self._create_staff(
                f"{role}@college.edu",
                f"{role.title()} User",
                role,
                self.department,
            )
            with self.subTest(role=role):
                response = self.client.post(
                    reverse("staff_login"),
                    {
                        "username": f"{role}@college.edu",
                        "password": "staffpass",
                        "department": self.department.pk,
                    },
                    follow=True,
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "Department Complaints")
                self.client.logout()

    def test_principal_cannot_post_teacher_dashboard_actions(self):
        principal_user, _ = self._create_staff(
            "principal@college.edu",
            "Principal",
            "principal",
            self.department,
        )
        self.client.force_login(principal_user)

        response = self.client.post(
            reverse(
                "teacher_dashboard:update_status",
                args=[self.complaint.complaint_id],
            ),
            {"status": "resolved"},
        )

        self.assertRedirects(response, reverse("adminpanel:dashboard_home"))
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.status, "pending")
        self.assertEqual(StatusHistory.objects.filter(complaint=self.complaint).count(), 0)

        feed_response = self.client.get(reverse("teacher_dashboard:notification_feed"))
        self.assertRedirects(feed_response, reverse("adminpanel:dashboard_home"))

    def test_inactive_staff_session_cannot_access_dashboard(self):
        self.staff_user.is_active = False
        self.staff_user.save(update_fields=["is_active"])
        self.client.force_login(self.staff_user)

        response = self.client.get(reverse("teacher_dashboard:dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("login")))

    def test_staff_without_department_cannot_access_dashboard(self):
        unassigned_user, _ = self._create_staff(
            "unassigned-dashboard@college.edu",
            "Unassigned Teacher",
            "teacher",
            None,
        )
        self.client.force_login(unassigned_user)

        response = self.client.get(reverse("teacher_dashboard:dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("staff_login"))

    def test_anonymous_users_cannot_access_staff_views(self):
        notification = StaffNotification.objects.get(
            recipient=self.staff_user,
            complaint=self.complaint,
        )
        requests = [
            ("get", reverse("teacher_dashboard:dashboard"), {}),
            (
                "get",
                reverse("teacher_dashboard:complaint_detail", args=[self.complaint.complaint_id]),
                {},
            ),
            ("get", reverse("teacher_dashboard:notification_feed"), {}),
            (
                "get",
                reverse("teacher_dashboard:notification_open", args=[notification.pk]),
                {},
            ),
            (
                "post",
                reverse("teacher_dashboard:update_status", args=[self.complaint.complaint_id]),
                {"status": "resolved"},
            ),
            (
                "post",
                reverse("teacher_dashboard:add_remark", args=[self.complaint.complaint_id]),
                {"remark_text": "Anonymous attempt"},
            ),
            (
                "post",
                reverse("teacher_dashboard:forward_complaint", args=[self.complaint.complaint_id]),
                {"department": self.destination_department.pk},
            ),
        ]

        for method, url, data in requests:
            with self.subTest(url=url):
                response = getattr(self.client, method)(url, data)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("login")))

    def test_student_cannot_access_staff_dashboard(self):
        self.client.force_login(self.student_user)

        response = self.client.get(reverse("teacher_dashboard:dashboard"))

        self.assertRedirects(response, reverse("staff_login"))

    def test_staff_cannot_access_other_department_complaints(self):
        other_category = Category.objects.create(
            name="Electronics",
            department=self.destination_department,
        )
        other_complaint = Complaint.objects.create(
            student=self.student,
            category=other_category,
            department=self.destination_department,
            title="Complaint in another department",
            description="This must stay outside the logged-in department.",
            location="Library",
        )
        self.client.force_login(self.staff_user)
        detail_url = reverse(
            "teacher_dashboard:complaint_detail",
            args=[other_complaint.complaint_id],
        )

        self.assertEqual(self.client.get(detail_url).status_code, 404)
        self.assertEqual(
            self.client.post(
                reverse("teacher_dashboard:update_status", args=[other_complaint.complaint_id]),
                {"status": "resolved"},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse("teacher_dashboard:add_remark", args=[other_complaint.complaint_id]),
                {"remark_text": "Unauthorized remark"},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse("teacher_dashboard:forward_complaint", args=[other_complaint.complaint_id]),
                {"department": self.department.pk},
            ).status_code,
            404,
        )
        other_complaint.refresh_from_db()
        self.assertEqual(other_complaint.status, "pending")
        self.assertEqual(other_complaint.department, self.destination_department)
        self.assertEqual(
            ComplaintActivityLog.objects.filter(
                complaint=other_complaint,
                action__in=[
                    ComplaintActivityLog.Action.STATUS_CHANGED,
                    ComplaintActivityLog.Action.REMARK_ADDED,
                    ComplaintActivityLog.Action.FORWARDED,
                ],
            ).count(),
            0,
        )

    def test_status_and_remark_create_student_notifications(self):
        self._login_staff()

        status_response = self.client.post(
            reverse("teacher_dashboard:update_status", args=[self.complaint.complaint_id]),
            {"status": "resolved"},
        )
        self.assertEqual(status_response.status_code, 302)

        remark_response = self.client.post(
            reverse("teacher_dashboard:add_remark", args=[self.complaint.complaint_id]),
            {"remark_text": "Technician has been informed and the projector will be checked today."},
        )
        self.assertEqual(remark_response.status_code, 302)

        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.status, "resolved")
        self.assertEqual(ComplaintActivityLog.objects.filter(complaint=self.complaint).count(), 4)
        self.assertEqual(ComplaintRemark.objects.filter(complaint=self.complaint).count(), 1)
        self.assertTrue(
            StudentNotification.objects.filter(student=self.student, complaint=self.complaint).exists()
        )

    def test_status_change_creates_history_once_and_keeps_existing_notifications(self):
        self._login_staff()
        update_url = reverse(
            "teacher_dashboard:update_status",
            args=[self.complaint.complaint_id],
        )

        first_response = self.client.post(update_url, {"status": "resolved"})

        self.assertEqual(first_response.status_code, 302)
        history = StatusHistory.objects.get(complaint=self.complaint)
        self.assertEqual(history.status, "resolved")
        self.assertEqual(history.updated_by, self.staff_profile)
        self.assertEqual(history.remarks, None)
        self.assertEqual(
            ComplaintActivityLog.objects.filter(
                complaint=self.complaint,
                action=ComplaintActivityLog.Action.STATUS_CHANGED,
            ).count(),
            1,
        )
        self.assertEqual(
            StudentNotification.objects.filter(
                student=self.student,
                complaint=self.complaint,
                message__contains="status changed to Resolved",
            ).count(),
            1,
        )

        second_response = self.client.post(update_url, {"status": "resolved"})

        self.assertEqual(second_response.status_code, 302)
        self.assertEqual(StatusHistory.objects.filter(complaint=self.complaint).count(), 1)
        self.assertEqual(
            ComplaintActivityLog.objects.filter(
                complaint=self.complaint,
                action=ComplaintActivityLog.Action.STATUS_CHANGED,
            ).count(),
            1,
        )
        self.assertEqual(
            StudentNotification.objects.filter(
                student=self.student,
                complaint=self.complaint,
                message__contains="status changed to Resolved",
            ).count(),
            1,
        )

    def test_forward_notifies_destination_staff_without_changing_status(self):
        source_notifications = {}
        for user in (self.staff_user, self.original_department_user):
            notification = StaffNotification.objects.get(
                recipient=user,
                complaint=self.complaint,
            )
            notification.mark_as_read()
            source_notifications[user.pk] = notification.short_description

        self.complaint.status = "in_progress"
        self.complaint.save(update_fields=["status"])
        self._login_staff()
        forward_url = reverse(
            "teacher_dashboard:forward_complaint",
            args=[self.complaint.complaint_id],
        )

        first_response = self.client.post(
            forward_url,
            {"department": self.destination_department.pk},
        )

        self.assertEqual(first_response.status_code, 302)
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.department, self.destination_department)
        self.assertEqual(self.complaint.status, "in_progress")
        self.assertEqual(
            ComplaintActivityLog.objects.filter(
                complaint=self.complaint,
                action=ComplaintActivityLog.Action.FORWARDED,
            ).count(),
            1,
        )
        self.assertTrue(
            StudentNotification.objects.filter(
                student=self.student,
                complaint=self.complaint,
                message__contains="was forwarded to Electronics Department",
            ).exists()
        )

        forwarding_description = (
            "Forwarded from Computer Engineering Department to Electronics Department."
        )
        for role in ("teacher", "hod", "staff", "admin"):
            notification = StaffNotification.objects.get(
                recipient=self.destination_staff[role],
                complaint=self.complaint,
            )
            self.assertEqual(notification.complaint_title, self.complaint.title)
            self.assertTrue(notification.short_description.startswith(forwarding_description))
            self.assertFalse(notification.is_read)

        self.assertFalse(
            StaffNotification.objects.filter(
                recipient=self.destination_staff["principal"],
                complaint=self.complaint,
            ).exists()
        )
        self.assertFalse(
            StaffNotification.objects.filter(
                recipient=self.inactive_destination_user,
                complaint=self.complaint,
            ).exists()
        )
        for user in (self.staff_user, self.original_department_user):
            notification = StaffNotification.objects.get(
                recipient=user,
                complaint=self.complaint,
            )
            self.assertTrue(notification.is_read)
            self.assertEqual(notification.short_description, source_notifications[user.pk])

        receiver = self.destination_staff["teacher"]
        receiver_notification = StaffNotification.objects.get(
            recipient=receiver,
            complaint=self.complaint,
        )
        receiver_notification.mark_as_read()
        self.client.force_login(receiver)
        dashboard_response = self.client.get(reverse("teacher_dashboard:dashboard"))
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertContains(dashboard_response, self.complaint.title)

        # Return the complaint, then forward it again to exercise notification upserts.
        self.assertEqual(
            self.client.post(
                forward_url,
                {"department": self.department.pk},
            ).status_code,
            302,
        )
        for user in (self.staff_user, self.original_department_user):
            StaffNotification.objects.get(
                recipient=user,
                complaint=self.complaint,
            ).mark_as_read()

        self.client.force_login(self.staff_user)
        repeated_response = self.client.post(
            forward_url,
            {"department": self.destination_department.pk},
        )

        self.assertEqual(repeated_response.status_code, 302)
        self.complaint.refresh_from_db()
        self.assertEqual(self.complaint.department, self.destination_department)
        self.assertEqual(self.complaint.status, "in_progress")
        self.assertEqual(
            StaffNotification.objects.filter(
                recipient=receiver,
                complaint=self.complaint,
            ).count(),
            1,
        )
        receiver_notification.refresh_from_db()
        self.assertFalse(receiver_notification.is_read)
        self.assertTrue(receiver_notification.short_description.startswith(forwarding_description))
        self.assertEqual(
            ComplaintActivityLog.objects.filter(
                complaint=self.complaint,
                action=ComplaintActivityLog.Action.FORWARDED,
            ).count(),
            3,
        )
