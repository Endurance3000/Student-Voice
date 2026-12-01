from django.test import TestCase
from django.urls import reverse

from complaints.models import Complaint, IdentityRevealLog
from departments.models import Category, Department
from users.models import Staff, Student, User


class AdminPanelTests(TestCase):
	def setUp(self):
		self.principal_user = User.objects.create_user(
			username="principal@college.edu",
			email="principal@college.edu",
			password="principalpass",
		)
		Staff.objects.create(
			user=self.principal_user,
			name="Principal",
			role="principal",
			department=None,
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
		self.department = Department.objects.create(name="Library", building="Main Block")
		self.category = Category.objects.create(name="Library", department=self.department)
		self.teacher_user = User.objects.create_user(
			username="teacher@college.edu",
			email="teacher@college.edu",
			password="teacherpass",
		)
		Staff.objects.create(
			user=self.teacher_user,
			name="Teacher",
			role="teacher",
			department=self.department,
		)
		self.complaint = Complaint.objects.create(
			student=self.student,
			category=self.category,
			department=self.department,
			title="Broken light in library",
			description="The lights on the second floor are not working.",
			location="Library",
		)

	def test_principal_dashboard_reads_canonical_complaints(self):
		self.client.login(username="principal@college.edu", password="principalpass")

		response = self.client.get(reverse("adminpanel:dashboard_home"))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.resolver_match.url_name, "dashboard_home")
		self.assertEqual(Complaint.objects.count(), 1)

	def test_principal_can_access_all_principal_views(self):
		self.client.force_login(self.principal_user)
		urls = [
			reverse("adminpanel:dashboard_home"),
			reverse("adminpanel:all_complaints"),
			reverse("adminpanel:analytics"),
			reverse("adminpanel:user_management"),
			reverse("adminpanel:complaint_detail", args=[self.complaint.complaint_id]),
			reverse("adminpanel:reveal_identity", args=[self.complaint.complaint_id]),
			reverse("adminpanel:audit_log"),
			reverse("adminpanel:reports"),
			reverse("adminpanel:export_csv"),
		]

		for url in urls:
			with self.subTest(url=url):
				response = self.client.get(url)
				self.assertEqual(response.status_code, 200)

	def test_teacher_cannot_access_principal_views(self):
		self.client.force_login(self.teacher_user)
		urls = [
			reverse("adminpanel:dashboard_home"),
			reverse("adminpanel:all_complaints"),
			reverse("adminpanel:analytics"),
			reverse("adminpanel:user_management"),
			reverse("adminpanel:complaint_detail", args=[self.complaint.complaint_id]),
			reverse("adminpanel:reveal_identity", args=[self.complaint.complaint_id]),
			reverse("adminpanel:audit_log"),
			reverse("adminpanel:reports"),
			reverse("adminpanel:export_csv"),
		]

		for url in urls:
			with self.subTest(url=url):
				response = self.client.get(url)
				self.assertRedirects(response, reverse("teacher_dashboard:dashboard"))

	def test_teacher_cannot_reveal_identity(self):
		self.client.force_login(self.teacher_user)

		response = self.client.post(
			reverse("adminpanel:reveal_identity", args=[self.complaint.complaint_id]),
			{"reason": "Verified repeated complaint history from the same location."},
		)

		self.assertRedirects(response, reverse("teacher_dashboard:dashboard"))
		self.assertFalse(IdentityRevealLog.objects.filter(complaint=self.complaint).exists())

	def test_teacher_cannot_create_accounts_through_principal_endpoint(self):
		self.client.force_login(self.teacher_user)

		response = self.client.post(
			reverse("adminpanel:user_management"),
			{
				"role": "student",
				"full_name": "Unauthorized Student",
				"email": "unauthorized@college.edu",
				"password1": "StudentPass123",
				"password2": "StudentPass123",
			},
		)

		self.assertRedirects(response, reverse("teacher_dashboard:dashboard"))
		self.assertFalse(User.objects.filter(email="unauthorized@college.edu").exists())

	def test_anonymous_users_cannot_access_principal_views(self):
		urls = [
			reverse("adminpanel:dashboard_home"),
			reverse("adminpanel:all_complaints"),
			reverse("adminpanel:analytics"),
			reverse("adminpanel:user_management"),
			reverse("adminpanel:complaint_detail", args=[self.complaint.complaint_id]),
			reverse("adminpanel:reveal_identity", args=[self.complaint.complaint_id]),
			reverse("adminpanel:audit_log"),
			reverse("adminpanel:reports"),
			reverse("adminpanel:export_csv"),
		]

		for url in urls:
			with self.subTest(url=url):
				response = self.client.get(url)
				self.assertRedirects(response, reverse("login"))

	def test_inactive_principal_cannot_access_principal_dashboard(self):
		self.principal_user.is_active = False
		self.principal_user.save(update_fields=["is_active"])
		self.client.force_login(self.principal_user)

		response = self.client.get(reverse("adminpanel:dashboard_home"), follow=True)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.request["PATH_INFO"], reverse("login"))

	def test_identity_reveal_creates_audit_log(self):
		self.client.login(username="principal@college.edu", password="principalpass")

		response = self.client.post(
			reverse("adminpanel:reveal_identity", args=[self.complaint.complaint_id]),
			{"reason": "Verified repeated complaint history from the same location."},
		)

		self.assertEqual(response.status_code, 302)
		self.assertTrue(IdentityRevealLog.objects.filter(complaint=self.complaint).exists())

	def test_principal_can_create_student_account(self):
		self.client.login(username="principal@college.edu", password="principalpass")

		response = self.client.post(
			reverse("adminpanel:user_management"),
			{
				"role": "student",
				"full_name": "New Student",
				"email": "newstudent@college.edu",
				"department": "",
				"password1": "StudentPass123",
				"password2": "StudentPass123",
			},
			follow=True,
		)

		self.assertEqual(response.status_code, 200)
		self.assertTrue(User.objects.filter(email="newstudent@college.edu").exists())
		self.assertTrue(Student.objects.filter(college_email="newstudent@college.edu").exists())
		self.client.logout()

		login_response = self.client.post(
			reverse("login"),
			{
				"role": "student",
				"email": "newstudent@college.edu",
				"password": "StudentPass123",
			},
		)
		self.assertRedirects(login_response, reverse("dashboard"))
		self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
