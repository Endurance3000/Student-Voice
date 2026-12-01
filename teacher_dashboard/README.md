# Staff Dashboard — Student's Voice

Anonymous complaint/suggestion management for staff, scoped to their own
department. Built with Django + Bootstrap 5 only (no React/Vue/Tailwind).

This module was built and validated end-to-end in a throwaway Django 6.0
project: migrations ran clean, the dashboard/detail pages rendered with
seeded data, and the full update-status → add-remark → forward flow was
exercised through Django's test client (including confirming a forwarded
complaint disappears from the original department's dashboard, and that no
student-identity field is ever rendered).

## 1. Drop the app in

Copy the `teacher_dashboard/` folder into your project root (next to
`manage.py`), then in **settings.py**:

```python
INSTALLED_APPS = [
    ...
    "teacher_dashboard",
]

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

LOGIN_URL = "/accounts/login/"   # or wherever your existing login view lives
```

In your project's root **urls.py**:

```python
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    ...
    path("teacher/", include("teacher_dashboard.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)  # dev only
```

Then:

```bash
python manage.py migrate
```

The dashboard is now live at `/teacher/`.

## 2. Two assumptions you'll likely need to adjust

**a) Complaint model** — the brief specifies the field list this module
expects (`complaint_id`, `title`, `description`, `category`, `department`,
`location`, `status`, `image`, `submitted_at`, `updated_at`). If your
project already has a `Complaint` model elsewhere, don't run this app's
migration — instead copy over the `Status`/`Department`/`Category`
`TextChoices` classes and the two supporting models (`ComplaintRemark`,
`ComplaintActivityLog`) into your existing app, point their `ForeignKey`
at your real model, and delete `teacher_dashboard/migrations/0001_initial.py`
in favor of your own migration.

**b) Staff → department mapping** — there's a `TeacherProfile` model
(`user`, `department`) as a minimal bridge, used only in one place:
`get_teacher_department()` at the top of `views.py`. If you already have a
staff profile model with a department on it, point that function at your
model instead. Everything else in the module reads through that function,
so it's a single-line change.

To create a staff account for testing:

```python
from django.contrib.auth import get_user_model
from teacher_dashboard.models import Complaint, TeacherProfile

user = get_user_model().objects.create_user("prof_mehta", password="...")
TeacherProfile.objects.create(
    user=user,
  department=Complaint.Department.COMPUTER,
    full_name="Prof. Mehta",
)
```

## 3. What's in each file

| File | Covers |
|---|---|
| `models.py` | `Complaint`, `ComplaintRemark`, `ComplaintActivityLog`, `TeacherProfile` |
| `forms.py` | Login, status update, remark, forward, and dashboard-filter forms |
| `views.py` | Login, dashboard, complaint detail, update status, add remark, forward |
| `decorators.py` | `@teacher_required` — login + department guard |
| `signals.py` | Auto-logs "Complaint Submitted" / "Assigned to X" the moment a complaint row is created, so the timeline is never empty |
| `urls.py` | `teacher_dashboard:dashboard`, `:complaint_detail`, `:update_status`, `:add_remark`, `:forward_complaint` |
| `templates/teacher_dashboard/` | `base.html`, `dashboard.html`, `complaint_detail.html`, `partials/_timeline.html` |
| `static/teacher_dashboard/` | `teacher_dashboard.css` (design tokens + components), `teacher_dashboard.js` (filter auto-submit, forward confirmation, image lightbox) |

## 4. Design notes

- Status → badge colour follows the spec exactly (Pending=yellow,
  In&nbsp;Progress=blue, Resolved=green, Rejected=red, Forwarded=dark),
  via `Complaint.status_badge_class`.
- **Forwarding** sets `status = FORWARDED` and changes `department`. Since
  every view filters complaints by the logged-in staff member's department,
  complaint naturally disappears from the old dashboard — no extra
  "hidden" flag needed. It shows up on the *new* department's dashboard
  with a "Forwarded" badge until that staff member picks a real status.
- The "Forwarded" stat card therefore means *"forwarded to you, not yet
  triaged,"* not "forwarded away by you."
- Anonymity is structural, not just a missing template block: no student
  identity field exists anywhere in these models, so there's nothing to
  accidentally leak.
