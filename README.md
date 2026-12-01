# Student Voice

**A Centralized Student Complaint Management System**

Student Voice is a web-based complaint management platform built with Django. It provides students with a structured way to submit and track complaints while enabling faculty members and administrators to review, manage, forward, and resolve issues through a centralized system.

The platform aims to improve communication, accountability, and transparency between students and their institution.

## Overview

Traditional complaint-handling processes can be difficult to track, manage, and monitor. Student Voice addresses this by providing a centralized platform where complaints can be submitted, assigned to relevant departments, and monitored throughout their lifecycle.

With role-based access and dedicated dashboards, the system supports students, department staff, teachers, and institutional administrators.

## Key Features

### Student Module
- Secure student authentication.
- Submit complaints with supporting information and attachments.
- Track complaint status and progress.
- View complaint history and updates.
- Receive notifications regarding complaint activity.
- Manage personal account information.

### Teacher and Staff Module
- Department-based complaint management.
- View complaints assigned to their department.
- Update complaint statuses.
- Add remarks and updates to complaints.
- Forward complaints to relevant departments.
- View complaint activity and manage notifications.

### Principal and Administration Module
- Centralized complaint monitoring.
- View and manage complaints across departments.
- Monitor complaint progress and status.
- Manage student and staff accounts.
- Access reports and complaint analytics.
- Export complaint data as CSV.
- Audit sensitive student-identity reveal actions.

### General Features
- Role-based access control.
- Department-based complaint assignment.
- Complaint status history.
- Notification management.
- Tracking IDs for complaints.
- Structured dashboards for different user roles.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Django | Backend web framework |
| SQLite / PostgreSQL | Database support, depending on configuration |
| HTML5 | Page structure |
| CSS3 | Styling |
| JavaScript | Frontend interactions |
| Bootstrap | Responsive interface |
| Pillow | Image handling |
| Git & GitHub | Version control |

## Project Structure

```text
Student-Voice/
│
├── adminpanel/          # Administrative functionality
├── apps/                # Shared application components
├── complaints/          # Complaint submission and tracking
├── config/              # Django project configuration
├── departments/         # Department management
├── notifications/       # Notification functionality
├── teacher_dashboard/   # Teacher and staff dashboard
├── users/               # Authentication and user management
│
├── static/              # Static assets
├── templates/           # HTML templates
│
├── manage.py
├── requirements.txt
└── .gitignore
```

## Getting Started

Follow these steps to run Student Voice locally.

### Prerequisites

- Python
- pip
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Endurance3000/Student-Voice.git
```

### 2. Navigate to the project directory

```bash
cd Student-Voice
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Create an administrator account

```bash
python manage.py createsuperuser
```

### 7. Start the development server

```bash
python manage.py runserver
```

Open the application at:

`http://127.0.0.1:8000/`

## Security Notes

- Keep secret keys and database credentials out of version control.
- Configure environment-specific settings before deployment.
- Use appropriate access permissions for each user role.
- Protect uploaded complaint attachments and student information.
- Do not use development settings in a production environment.

## Project Contribution

Student Voice was developed as a collaborative academic project. Development responsibilities were divided among team members, with different modules contributing to the overall system.

## Future Improvements

Potential areas for further development include:

- Enhanced complaint analytics and reporting.
- Improved complaint timelines and communication.
- More comprehensive account and department management.
- Advanced filtering and search capabilities.
- Production deployment and security hardening.

## License

This project is currently an academic project. Please contact the repository owner before reusing or redistributing it.

---

**Student Voice — Making student concerns easier to raise, manage, and resolve.**