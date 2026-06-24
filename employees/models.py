from django.db import models
from django.db.models import Avg, Sum
from django.utils import timezone
from dateutil.relativedelta import relativedelta
from django.core.validators import MinValueValidator, FileExtensionValidator
from django.conf import settings
from django.core.exceptions import ValidationError
import random
import os

# -------------------------------
# Path for storing employee photos
# -------------------------------
def employee_photo_path(instance, filename):
    ext = filename.split('.')[-1]
    filename = f"{instance.employee_id}_photo.{ext}"
    return os.path.join('employee_photos', filename)


# ============================
# Department Model
# ============================
class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    manager = models.ForeignKey(
        'Employee',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_departments'
    )

    class Meta:
        ordering = ['name']
        verbose_name = 'Department'
        verbose_name_plural = 'Departments'

    def __str__(self):
        return self.name

    @property
    def active_employees(self):
        return self.employees.filter(
            models.Q(termination_date__isnull=True) |
            models.Q(termination_date__gt=timezone.now().date())
        )

    @property
    def employee_count(self):
        return self.active_employees.count()

    @property
    def average_salary(self):
        result = self.active_employees.aggregate(avg_salary=Avg('salary'))
        return result['avg_salary'] or 0

    @property
    def salary_expenditure(self):
        return self.active_employees.aggregate(total=Sum('salary'))['total'] or 0

    def clean(self):
        if self.budget and self.salary_expenditure > self.budget:
            raise ValidationError("Department budget cannot be less than total employee salaries")


# ============================
# Employee Model
# ============================
class Employee(models.Model):
    EMPLOYMENT_TYPE_CHOICES = [
        ('FT', 'Full-time'),
        ('PT', 'Part-time'),
        ('CN', 'Contract'),
        ('IN', 'Intern'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='employee_profile'
    )
    employee_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False
    )
    department = models.ForeignKey(
        'Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='employees'
    )
    position = models.CharField(max_length=100)
    employment_type = models.CharField(
        max_length=2,
        choices=EMPLOYMENT_TYPE_CHOICES,
        default='FT'
    )
    salary = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    hire_date = models.DateField(default=timezone.now)
    termination_date = models.DateField(null=True, blank=True)

    emergency_contact = models.CharField(max_length=100, blank=True)
    emergency_phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    bank_account = models.CharField(max_length=50, blank=True)
    bank_name = models.CharField(max_length=100, blank=True)

    photo = models.ImageField(
        upload_to=employee_photo_path,
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png'])]
    )
    resume = models.FileField(
        upload_to='employee_docs/resumes/',
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_employees'
    )

    class Meta:
        ordering = ['user__last_name', 'user__first_name']
        verbose_name = 'Employee'
        verbose_name_plural = 'Employees'
        permissions = [
            ('export_employee', 'Can export employee data'),
            ('view_sensitive_info', 'Can view sensitive employee information'),
        ]

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.employee_id})"

    @property
    def is_active(self):
        return self.termination_date is None or self.termination_date > timezone.now().date()

    @property
    def formatted_salary(self):
        return f"${self.salary:,.2f}"

    def generate_employee_id(self):
        dept_code = (self.department.name[:3].upper() if self.department and self.department.name else "EMP")
        year = str(timezone.now().year)[-2:]
        rand_num = f"{random.randint(1, 999):03d}"
        return f"{dept_code}-{year}-{rand_num}"

    def save(self, *args, **kwargs):
        if not self.employee_id:
            for _ in range(5):  # retry to avoid duplicate employee_id
                new_id = self.generate_employee_id()
                if not Employee.objects.filter(employee_id=new_id).exists():
                    self.employee_id = new_id
                    break
        super().save(*args, **kwargs)


# ============================
# EmployeeDocument Model
# ============================
class EmployeeDocument(models.Model):
    DOCUMENT_TYPES = [
        ('RESUME', 'Resume'),
        ('CONTRACT', 'Employment Contract'),
        ('CERT', 'Certification'),
        ('OTHER', 'Other'),
    ]

    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    document_type = models.CharField(max_length=10, choices=DOCUMENT_TYPES)
    file = models.FileField(upload_to='employee_docs/')
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )

    def __str__(self):
        return f"{self.get_document_type_display()} - {self.employee}"


# ============================
# EmployeeHistory Model
# ============================
class EmployeeHistory(models.Model):
    ACTION_CHOICES = [
        ('CREATE', 'Created'),
        ('UPDATE', 'Updated'),
        ('DELETE', 'Deleted'),
    ]

    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )
    changed_field = models.CharField(max_length=50, blank=True)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_action_display()} {self.employee} by {self.changed_by}"
