from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def staff_required(view_func):
    """
    Ensures the logged-in user is a staff member with an assigned department.
    Stacks on top of @login_required so anonymous users still get sent to
    the login page first.
    """

    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_active:
            return redirect("staff_login")

        staff_profile = getattr(request.user, "staff", None)
        if staff_profile and staff_profile.role == "principal":
            return redirect("adminpanel:dashboard_home")

        if (
            staff_profile is None
            or staff_profile.role not in staff_profile.DEPARTMENT_DASHBOARD_ROLES
            or staff_profile.department_id is None
        ):
            messages.error(
                request, "Your account isn't set up as a staff/department reviewer."
            )
            return redirect("staff_login")
        return view_func(request, *args, **kwargs)

    return _wrapped


teacher_required = staff_required
