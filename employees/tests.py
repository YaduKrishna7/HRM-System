from django.test import TestCase, RequestFactory
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Department, Employee
from .forms import EmployeeForm

User = get_user_model()

class DepartmentModelTest(TestCase):
    def setUp(self):
        self.department = Department.objects.create(
            name="Human Resources",
            description="HR Department",
            budget=100000
        )

    def test_department_creation(self):
        self.assertEqual(self.department.name, "Human Resources")
        self.assertEqual(self.department.employee_count, 0)
        self.assertEqual(str(self.department), "Human Resources")

class EmployeeModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            password="testpass123",
            first_name="John",
            last_name="Doe"
        )
        self.department = Department.objects.create(name="IT")
        self.employee = Employee.objects.create(
            user=self.user,
            department=self.department,
            position="Developer",
            salary=5000
        )

    def test_employee_creation(self):
        self.assertEqual(self.employee.user.get_full_name(), "John Doe")
        self.assertTrue(self.employee.employee_id.startswith("IT-"))
        self.assertTrue(self.employee.is_active)

    def test_employee_termination(self):
        self.employee.termination_date = "2023-01-01"
        self.employee.save()
        self.assertFalse(self.employee.is_active)

class EmployeeFormTest(TestCase):
    def test_valid_form(self):
        form_data = {
            'position': 'Manager',
            'salary': 60000,
            'employment_type': 'FT'
        }
        form = EmployeeForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_salary(self):
        form_data = {
            'position': 'Intern',
            'salary': 1200,
            'employment_type': 'IN'
        }
        form = EmployeeForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('salary', form.errors)

class EmployeeViewsTest(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user = User.objects.create_user(
            username="admin",
            password="adminpass",
            role="ADMIN"
        )
        self.department = Department.objects.create(name="Finance")
        self.employee = Employee.objects.create(
            user=self.user,
            department=self.department,
            position="Analyst",
            salary=70000
        )

    def test_employee_list_view(self):
        url = reverse('employees:employee_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Analyst")

    def test_employee_create_view(self):
        url = reverse('employees:employee_create')
        self.client.force_login(self.user)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)