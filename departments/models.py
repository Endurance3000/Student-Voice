from django.db import models
import uuid


class Department(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    name = models.CharField(max_length=100)
    building = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "departments"

    def __str__(self):
        return self.name


class Category(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    name = models.CharField(max_length=100)
    department = models.ForeignKey(
        Department,
        on_delete=models.RESTRICT,
        db_column="department_id"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def routed_dept_name(self):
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
        return ROUTING_MAP.get(self.name, self.department.name if self.department else "General Administration")

    class Meta:
        db_table = "categories"

    def __str__(self):
        return f"{self.name} ({self.department.name})"