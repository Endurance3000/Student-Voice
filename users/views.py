from functools import wraps

from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from adminpanel.views import _principal_redirect
from teacher_dashboard.views import get_staff_department
from .forms import RoleLoginForm
from .models import Staff, Student, User
from complaints.models import Complaint
from notifications.models import Notification


LOGIN_BACKEND = 'django.contrib.auth.backends.ModelBackend'

def get_student_profile(user):
    if not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        raise PermissionDenied

    try:
        return Student.objects.get(user=user)
    except Student.DoesNotExist:
        raise PermissionDenied from None


def student_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_active or not hasattr(request.user, "student"):
            return redirect("login")
        return view_func(request, *args, **kwargs)

    return _wrapped


def home(request):
    return render(request, 'users/home.html')


def login_view(request):
    if request.user.is_authenticated:
        if not request.user.is_active:
            auth_logout(request)
        else:
            staff_profile = getattr(request.user, 'staff', None)
            if staff_profile:
                if staff_profile.role == 'principal':
                    return redirect('adminpanel:dashboard_home')
                if (
                    staff_profile.role in Staff.DEPARTMENT_DASHBOARD_ROLES
                    and staff_profile.department_id
                ):
                    return redirect('teacher_dashboard:dashboard')
                return redirect('home')
            if hasattr(request.user, 'student'):
                return redirect('dashboard')
            return redirect('home')
        
    if request.method == 'POST':
        form = RoleLoginForm(request.POST)
        if form.is_valid():
            role = form.cleaned_data['role']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            user = None
            student_profile = Student.objects.filter(college_email__iexact=email).select_related('user').first()
            staff_profile = None
            matching_users = list(User.objects.filter(email__iexact=email)[:2])

            if len(matching_users) > 1:
                form.add_error("email", "More than one account is associated with that email address.")
            elif student_profile:
                user = student_profile.user
            elif matching_users:
                user = matching_users[0]
                if user:
                    staff_profile = getattr(user, 'staff', None)

            if user is None:
                if not form.has_error("email"):
                    form.add_error('email', 'No account found for that email address.')
            elif authenticate(request, username=user.get_username(), password=password) is None:
                form.add_error('password', 'Incorrect password for that account.')
            elif role == 'student':
                if student_profile is None:
                    form.add_error('role', 'That email is not registered as a student account.')
                else:
                    auth_login(request, user, backend=LOGIN_BACKEND)
                    next_url = request.GET.get('next')
                    if not next_url or not url_has_allowed_host_and_scheme(
                        next_url,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        next_url = reverse('dashboard')
                    return redirect(next_url)
            elif role == 'teacher':
                if not staff_profile or staff_profile.role != 'teacher':
                    form.add_error('role', 'That email is not registered as a teacher account.')
                else:
                    auth_login(request, user, backend=LOGIN_BACKEND)
                    return redirect('teacher_dashboard:dashboard')
            elif role == 'principal':
                if not staff_profile or staff_profile.role != 'principal':
                    form.add_error('role', 'That email is not registered as a principal account.')
                else:
                    auth_login(request, user, backend=LOGIN_BACKEND)
                    return redirect('adminpanel:dashboard_home')
            else:
                form.add_error('role', 'Please choose a valid role.')
    else:
        form = RoleLoginForm()
        
    return render(request, 'users/login.html', {'form': form})


def logout_view(request):
    auth_logout(request)
    return render(request, 'users/logout.html')


@student_required
def dashboard(request):
    profile = get_student_profile(request.user)
    student_complaints = Complaint.objects.filter(student=profile)
    
    stats = {
        'total': student_complaints.count(),
        'pending': student_complaints.filter(status='pending').count(),
        'in_progress': student_complaints.filter(status='in_progress').count(),
        'resolved': student_complaints.filter(status='resolved').count(),
        'rejected': student_complaints.filter(status='rejected').count(),
    }
    
    notifications = Notification.objects.filter(student=profile, is_read=False).order_by('-created_at')
    
    filtered_complaints = student_complaints
    
    search_query = request.GET.get('search', '').strip()
    if search_query:
        filtered_complaints = filtered_complaints.filter(title__icontains=search_query)
        
    status_filter = request.GET.get('status', '').strip().lower()
    if status_filter and status_filter != 'all':
        filtered_complaints = filtered_complaints.filter(status=status_filter)
        
    sort_by = request.GET.get('sort', 'newest').strip()
    if sort_by == 'oldest':
        filtered_complaints = filtered_complaints.order_by('created_at')
    else:
        filtered_complaints = filtered_complaints.order_by('-created_at')
        
    recent_complaints = filtered_complaints[:5]
    original_status_filter = request.GET.get('status', 'All')
    
    context = {
        'stats': stats,
        'notifications': notifications,
        'recent_complaints': recent_complaints,
        'search_query': search_query,
        'status_filter': original_status_filter,
        'sort_by': sort_by,
        'total_filtered': filtered_complaints.count(),
    }
    return render(request, 'complaints/dashboard.html', context)
