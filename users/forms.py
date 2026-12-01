from django import forms



class RoleLoginForm(forms.Form):
    role = forms.ChoiceField(
        choices=[
            ("student", "Student"),
            ("teacher", "Teacher"),
            ("principal", "Principal"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
        label="I am a",
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "Enter email address"}),
    )
    password = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter password"}),
    )
