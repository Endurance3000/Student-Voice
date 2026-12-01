from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import PermissionDenied

from users.models import Staff


class DepartmentEmailBackend(ModelBackend):
    """Authenticate staff by email, password, and selected department."""

    def authenticate(self, request, username=None, password=None, department=None, **kwargs):
        email = (kwargs.get("email") or username or "").strip().lower()
        if not email or not password or not department:
            return None

        UserModel = get_user_model()
        try:
            user = UserModel.objects.get(email__iexact=email)
        except UserModel.DoesNotExist:
            raise PermissionDenied
        except UserModel.MultipleObjectsReturned:
            raise PermissionDenied

        if not self.user_can_authenticate(user):
            raise PermissionDenied
        if not user.check_password(password):
            raise PermissionDenied

        profile = getattr(user, "staff", None)
        department_id = getattr(department, "pk", department)
        if (
            profile is None
            or profile.role not in Staff.DEPARTMENT_DASHBOARD_ROLES
            or profile.department_id != department_id
        ):
            raise PermissionDenied

        return user