from django import forms
from django.contrib.auth import get_user_model

from departments.models import Department
from users.models import Staff, Student


class AccountCreateForm(forms.Form):
    ROLE_CHOICES = [
        ("student", "Student"),
        ("teacher", "Teacher"),
        ("principal", "Principal"),
    ]

    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Role",
    )
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name"}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "Email address"}),
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        empty_label="No department",
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Department",
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Password"}),
    )
    password2 = forms.CharField(
        label="Confirm Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Confirm password"}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        User = get_user_model()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("The two password fields didn't match.")
        return password2

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")
        department = cleaned_data.get("department")

        if role in {"teacher", "principal"} and role == "teacher" and department is None:
            self.add_error("department", "Teachers must be assigned to a department.")

        return cleaned_data

    def save(self):
        User = get_user_model()
        email = self.cleaned_data["email"]
        role = self.cleaned_data["role"]
        full_name = self.cleaned_data["full_name"].strip()
        password = self.cleaned_data["password1"]
        department = self.cleaned_data.get("department")

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=full_name.split()[0],
            last_name=" ".join(full_name.split()[1:]),
        )

        if role == "student":
            Student.objects.create(
                user=user,
                college_email=email,
                full_name=full_name,
            )
        else:
            Staff.objects.create(
                user=user,
                name=full_name,
                role=role,
                department=department if role == "teacher" else None,
            )

        return user