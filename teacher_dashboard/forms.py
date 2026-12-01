from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserChangeForm, UserCreationForm

from departments.models import Department

from .models import Complaint, ComplaintRemark


class StaffAuthenticationForm(AuthenticationForm):
    """Login by email + department + password."""

    username = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={"class": "form-control", "autocomplete": "email"}),
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        empty_label="Select Department",
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Department",
    )

    def clean(self):
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        department = self.cleaned_data.get("department")

        if username and password and department:
            self.user_cache = authenticate(
                self.request,
                username=username,
                password=password,
                department=department,
            )
            if self.user_cache is None:
                raise forms.ValidationError(
                    "Please check your email, password, and department."
                )
            self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data


class StaffCreationForm(UserCreationForm):
    """Admin add form for creating staff accounts with department access."""

    EMAIL_DOMAIN = "@khec.edu.np"

    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "form-control"}))
    role = forms.ChoiceField(
        choices=[("teacher", "Teacher"), ("hod", "HOD"), ("staff", "Staff"), ("admin", "Admin"), ("principal", "Principal")],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    password2 = forms.CharField(
        label="Password confirmation",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = get_user_model()
        fields = ("username", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if not email.endswith(self.EMAIL_DOMAIN):
            raise forms.ValidationError(
                f"Email must end with {self.EMAIL_DOMAIN}."
            )
        if get_user_model().objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("The two password fields didn't match.")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data["email"]
        user.username = email
        user.email = email
        user._staff_profile_data = {
            "department": self.cleaned_data["department"],
            "role": self.cleaned_data["role"],
        }
        if commit:
            user.save()
        return user


class StaffChangeForm(UserChangeForm):
    """Admin edit form that keeps department management on the profile inline."""

    class Meta:
        model = get_user_model()
        fields = ("username", "email", "is_active", "is_staff", "is_superuser")


class StatusUpdateForm(forms.ModelForm):
    """
    Section 3 — Update Status.
    Deliberately excludes Status.FORWARDED: forwarding is its own action
    (ForwardComplaintForm) that also moves the complaint to a new
    department, so it isn't offered as a plain status choice here.
    """

    status = forms.ChoiceField(
        choices=[
            ("pending", "Pending"),
            ("in_progress", "In Progress"),
            ("resolved", "Resolved"),
            ("rejected", "Rejected"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
        label="",
    )

    class Meta:
        model = Complaint
        fields = ["status"]


class RemarkForm(forms.ModelForm):
    """Section 4 — Add Remarks."""
    remark_text = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "e.g. Maintenance team informed. Inspection scheduled tomorrow.",
            }
        ),
        label="",
    )

    class Meta:
        model = ComplaintRemark
        fields = ["remark_text"]
        labels = {"remark_text": ""}
        widgets = {
            "remark_text": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "e.g. Maintenance team informed. Inspection scheduled tomorrow.",
                }
            )
        }

    # Remarks are optional; the view will ignore empty submissions.


class ForwardComplaintForm(forms.Form):
    """Section 5 — Forward Complaint."""

    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Forward to department",
    )

    def __init__(self, *args, current_department=None, **kwargs):
        super().__init__(*args, **kwargs)
        self._current_department = current_department
        if current_department:
            self.fields["department"].queryset = Department.objects.exclude(pk=current_department.pk)

    def clean_department(self):
        department = self.cleaned_data["department"]
        if self._current_department and department.pk == self._current_department.pk:
            raise forms.ValidationError(
                "Complaint is already assigned to this department."
            )
        return department


class DashboardFilterForm(forms.Form):
    """Section 7 — Dashboard Filters (search box, status filter, sort)."""

    SORT_CHOICES = [
        ("-created_at", "Newest First"),
        ("created_at", "Oldest First"),
    ]

    q = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Search by title, description or complaint ID…",
            }
        ),
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", "All Statuses")]
        + [
            ("pending", "Pending"),
            ("in_progress", "In Progress"),
            ("resolved", "Resolved"),
            ("rejected", "Rejected"),
        ],
        widget=forms.Select(attrs={"class": "form-select", "data-sv-autosubmit": "1"}),
    )
    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        widget=forms.Select(attrs={"class": "form-select", "data-sv-autosubmit": "1"}),
    )
