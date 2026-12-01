from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from .models import Complaint, StatusHistory
from notifications.models import Notification
from departments.models import Department, Category
from .forms import ComplaintForm
from users.views import get_student_profile, student_required

ROUTING_MAP = {
    'Computer': 'Computer Engineering Department',
    'Civil': 'Civil Engineering Department',
    'ECA': 'Electronics Department',
    'Architecture': 'Architecture Department',
    'BCA-IT / BIT': 'Computer/IT Department',
    'Academic Department': 'Academic Administration',
    'Examination Cell': 'Exam Section',
    'Administration Office': 'Administration Office',
    'Accounts/Finance': 'Accounts/Finance Office',
    'Library': 'Library',
    'IT Support / Computer Lab': 'IT Support',
    'Maintenance / Facilities': 'Maintenance',
    'Transportation': 'Transportation',
    'Cafeteria / Canteen': 'Cafeteria',
    'Sports Department': 'Sports Department',
    'Student Affairs / Student Welfare': 'Student Affairs',
    'Disciplinary Committee': 'Disciplinary Committee',
}


def get_routed_department(category):
    """
    Look up the corresponding Department record based on the chosen category
    using the application's ROUTING_MAP.
    """
    return category.department


@student_required
def complaint_list(request):
    return redirect('dashboard')


@student_required
def submit_complaint(request):
    profile = get_student_profile(request.user)
    
    if request.method == 'POST':
        form = ComplaintForm(request.POST, request.FILES)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.student = profile
            complaint.category = form.cleaned_data['category']
            complaint.location = form.cleaned_data['location']
            complaint.department = get_routed_department(complaint.category)
            complaint.save()
            
            messages.success(
                request, 
                f"Success! Your complaint has been submitted. The generated tracking ID is <strong>{complaint.tracking_id}</strong>."
            )
            return redirect('dashboard')
    else:
        form = ComplaintForm()
        
    context = {
        'form': form,
        'categories': Category.objects.all(),
    }
    return render(request, 'complaints/submit.html', context)


@student_required
def complaint_history(request):
    profile = get_student_profile(request.user)
    student_complaints = Complaint.objects.filter(student=profile)
    
    # Search title
    search_query = request.GET.get('search', '').strip()
    if search_query:
        student_complaints = student_complaints.filter(title__icontains=search_query)
        
    # Filter status
    status_filter = request.GET.get('status', '').strip().lower()
    if status_filter and status_filter != 'all':
        student_complaints = student_complaints.filter(status=status_filter)
        
    # Sort date
    sort_by = request.GET.get('sort', 'newest').strip()
    if sort_by == 'oldest':
        student_complaints = student_complaints.order_by('created_at')
    else:
        student_complaints = student_complaints.order_by('-created_at')
        
    original_status_filter = request.GET.get('status', 'All')
    
    context = {
        'complaints': student_complaints,
        'search_query': search_query,
        'status_filter': original_status_filter,
        'sort_by': sort_by,
    }
    return render(request, 'complaints/history.html', context)


@student_required
def complaint_detail(request, complaint_id):
    profile = get_student_profile(request.user)
    # Query using unique candidate field tracking_id instead of integer PK
    complaint = get_object_or_404(Complaint, tracking_id=complaint_id, student=profile)
    
    # Lowercase status lookup for tracking timeline
    status_steps = {
        'pending': 1,
        'in_progress': 2,
        'resolved': 3,
        'rejected': 3,
    }
    current_step = status_steps.get(complaint.status, 1)
    
    context = {
        'complaint': complaint,
        'current_step': current_step,
    }
    return render(request, 'complaints/detail.html', context)


@student_required
@require_POST
def clear_notifications(request):
    profile = get_student_profile(request.user)
    Notification.objects.filter(student=profile, is_read=False).update(is_read=True)
    return redirect(request.META.get('HTTP_REFERER', 'dashboard'))
