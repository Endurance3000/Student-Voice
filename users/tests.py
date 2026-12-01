from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse

from departments.models import Department
from users.models import Staff, Student, User
from users.views import get_student_profile


class LoginRouteTests(TestCase):
	def setUp(self):
		self.department = Department.objects.create(name="Computer Engineering Department")
		self.student_user = User.objects.create_user(
			username="student1",
			email="student1@college.edu",
			password="studentpass",
		)
		Student.objects.create(
			user=self.student_user,
			college_email="student1@college.edu",
			full_name="Student One",
		)
		self.teacher_user = User.objects.create_user(
			username="teacher1@college.edu",
			email="teacher1@college.edu",
			password="teacherpass",
		)
		Staff.objects.create(
			user=self.teacher_user,
			name="Teacher One",
			role="teacher",
			department=self.department,
		)

	def test_student_and_staff_login_routes_have_distinct_names(self):
		self.assertEqual(reverse("login"), "/login/")
		self.assertEqual(reverse("staff_login"), "/accounts/login/")
		self.assertNotEqual(reverse("login"), reverse("staff_login"))

	def test_student_login_routes_to_dashboard(self):
		response = self.client.post(
			reverse("login"),
			{"role": "student", "email": "student1@college.edu", "password": "studentpass"},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("dashboard"))
		dashboard_response = self.client.get(reverse("dashboard"))
		self.assertEqual(dashboard_response.status_code, 200)
		self.assertContains(dashboard_response, "Student Dashboard")

	def test_student_login_rejects_external_next_url(self):
		response = self.client.post(
			f"{reverse('login')}?next=https://attacker.example/",
			{"role": "student", "email": "student1@college.edu", "password": "studentpass"},
		)

		self.assertRedirects(response, reverse("dashboard"))

	def test_staff_role_login_rejects_duplicate_user_emails(self):
		User.objects.create_user(
			username="duplicate-teacher",
			email="teacher1@college.edu",
			password="anotherpass",
		)

		response = self.client.post(
			reverse("login"),
			{"role": "teacher", "email": "teacher1@college.edu", "password": "teacherpass"},
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "More than one account is associated with that email address.")
		self.assertNotIn("_auth_user_id", self.client.session)

	def test_teacher_login_routes_to_teacher_dashboard(self):
		response = self.client.post(
			reverse("login"),
			{"role": "teacher", "email": "teacher1@college.edu", "password": "teacherpass"},
		)
		self.assertEqual(response.status_code, 302)
		self.assertEqual(response.url, reverse("teacher_dashboard:dashboard"))

	def test_staff_cannot_access_student_views_or_get_a_student_profile(self):
		self.client.force_login(self.teacher_user)
		urls = [
			reverse("dashboard"),
			reverse("complaint_list"),
			reverse("submit_complaint"),
			reverse("complaint_history"),
			reverse("clear_notifications"),
			reverse("complaint_detail", args=["unowned-complaint"]),
		]

		for url in urls:
			with self.subTest(url=url):
				response = self.client.get(url)
				self.assertEqual(response.status_code, 302)
				self.assertEqual(response.url, reverse("login"))

		self.assertFalse(Student.objects.filter(user=self.teacher_user).exists())

	def test_student_profile_helper_only_returns_existing_active_student_profiles(self):
		self.assertEqual(get_student_profile(self.student_user), self.student_user.student)

		principal_user = User.objects.create_user(
			username="principal@college.edu",
			email="principal@college.edu",
			password="principalpass",
		)
		Staff.objects.create(
			user=principal_user,
			name="Principal",
			role="principal",
		)
		unprofiled_user = User.objects.create_user(
			username="unprofiled",
			email="unprofiled@college.edu",
			password="userpass",
		)
		inactive_student_user = User.objects.create_user(
			username="inactive-student",
			email="inactive-student@college.edu",
			password="studentpass",
			is_active=False,
		)
		Student.objects.create(
			user=inactive_student_user,
			college_email="inactive-student@college.edu",
			full_name="Inactive Student",
		)

		for user in (
			self.teacher_user,
			principal_user,
			unprofiled_user,
			inactive_student_user,
			AnonymousUser(),
		):
			with self.subTest(user=user):
				with self.assertRaises(PermissionDenied):
					get_student_profile(user)

		self.assertFalse(Student.objects.filter(user=unprofiled_user).exists())

	def test_inactive_teacher_cannot_login_through_role_route(self):
		self.teacher_user.is_active = False
		self.teacher_user.save(update_fields=["is_active"])

		response = self.client.post(
			reverse("login"),
			{"role": "teacher", "email": "teacher1@college.edu", "password": "teacherpass"},
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Incorrect password for that account.")
		self.assertNotIn("_auth_user_id", self.client.session)

	def test_principal_login_routes_to_principal_dashboard(self):
		principal_user = User.objects.create_user(
			username="principal@college.edu",
			email="principal@college.edu",
			password="principalpass",
		)
		Staff.objects.create(
			user=principal_user,
			name="Principal",
			role="principal",
		)

		response = self.client.post(
			reverse("login"),
			{"role": "principal", "email": "principal@college.edu", "password": "principalpass"},
		)

		self.assertRedirects(response, reverse("adminpanel:dashboard_home"))

	def test_submitted_role_must_match_staff_profile(self):
		principal_user = User.objects.create_user(
			username="principal@college.edu",
			email="principal@college.edu",
			password="principalpass",
		)
		Staff.objects.create(
			user=principal_user,
			name="Principal",
			role="principal",
		)

		response = self.client.post(
			reverse("login"),
			{"role": "teacher", "email": "principal@college.edu", "password": "principalpass"},
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "That email is not registered as a teacher account.")
		self.assertNotIn("_auth_user_id", self.client.session)

	def test_authenticated_department_staff_returns_to_staff_dashboard(self):
		hod_user = User.objects.create_user(
			username="hod@college.edu",
			email="hod@college.edu",
			password="hodpass",
		)
		Staff.objects.create(
			user=hod_user,
			name="Department HOD",
			role="hod",
			department=self.department,
		)
		self.client.force_login(hod_user)

		response = self.client.get(reverse("login"))

		self.assertRedirects(response, reverse("teacher_dashboard:dashboard"))
		self.assertFalse(Student.objects.filter(user=hod_user).exists())

	def test_wrong_password_shows_password_error(self):
		response = self.client.post(
			reverse("login"),
			{"role": "student", "email": "student1@college.edu", "password": "wrongpass"},
		)
		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Incorrect password for that account.")
