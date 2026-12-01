from django.test import TestCase
from django.urls import reverse

from complaints.models import Complaint
from departments.models import Category, Department
from notifications.models import Notification
from users.models import Staff, Student, User


class StudentNotificationAccessTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Library")
        self.category = Category.objects.create(
            name="Facilities",
            department=self.department,
        )

        self.student_user = User.objects.create_user(
            username="student@college.edu",
            email="student@college.edu",
            password="studentpass",
        )
        self.student = Student.objects.create(
            user=self.student_user,
            college_email="student@college.edu",
            full_name="Student One",
        )
        self.other_student_user = User.objects.create_user(
            username="other-student@college.edu",
            email="other-student@college.edu",
            password="studentpass",
        )
        self.other_student = Student.objects.create(
            user=self.other_student_user,
            college_email="other-student@college.edu",
            full_name="Student Two",
        )

        self.staff_user = User.objects.create_user(
            username="staff@college.edu",
            email="staff@college.edu",
            password="staffpass",
        )
        Staff.objects.create(
            user=self.staff_user,
            name="Department Staff",
            role="staff",
            department=self.department,
        )
        self.principal_user = User.objects.create_user(
            username="principal@college.edu",
            email="principal@college.edu",
            password="principalpass",
        )
        Staff.objects.create(
            user=self.principal_user,
            name="Principal",
            role="principal",
        )
        self.unprofiled_user = User.objects.create_user(
            username="unprofiled@college.edu",
            email="unprofiled@college.edu",
            password="userpass",
        )

        self.student_complaint = Complaint.objects.create(
            student=self.student,
            category=self.category,
            department=self.department,
            title="Student complaint",
            description="Visible only to the owner.",
        )
        self.other_complaint = Complaint.objects.create(
            student=self.other_student,
            category=self.category,
            department=self.department,
            title="Other student's complaint",
            description="Must not be exposed.",
        )
        Notification.objects.create(
            student=self.student,
            complaint=self.student_complaint,
            message="Your complaint was updated.",
        )
        Notification.objects.create(
            student=self.other_student,
            complaint=self.other_complaint,
            message="Private notification for another student.",
        )

    def test_anonymous_user_cannot_access_notifications(self):
        response = self.client.get(reverse("notification_list"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('notification_list')}",
        )

    def test_staff_principal_and_unprofiled_user_cannot_access_notifications(self):
        for user in (self.staff_user, self.principal_user, self.unprofiled_user):
            with self.subTest(user=user):
                self.client.force_login(user)

                response = self.client.get(reverse("notification_list"))

                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.url, reverse("login"))

    def test_student_sees_only_their_own_notifications(self):
        self.client.force_login(self.student_user)

        response = self.client.get(reverse("notification_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your complaint was updated.")
        self.assertContains(response, self.student_complaint.title)
        self.assertNotContains(response, "Private notification for another student.")
        self.assertNotContains(response, self.other_complaint.title)
