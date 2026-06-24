from django.test import TestCase, RequestFactory
from django.urls import reverse
from django.utils import timezone
from django.contrib.messages import get_messages
from accounts.models import CustomUser
from .models import Attendance, LeaveRequest
from .forms import AttendanceForm, LeaveRequestForm
import datetime


class AttendanceTests(TestCase):
    def setUp(self):
        self.hr = CustomUser.objects.create_user(
            username='hr', password='testpass123', role='HR'
        )
        self.employee = CustomUser.objects.create_user(
            username='employee', password='testpass123', role='Employee'
        )
        self.today = timezone.now().date()

    # --- Attendance Tests ---
    def test_employee_mark_own_attendance(self):
        self.client.force_login(self.employee)
        response = self.client.post(reverse('attendance:mark'), {
            'employee': self.employee.pk,
            'date': self.today,
            'check_in': '09:00',
            'status': 'P'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Attendance.objects.filter(employee=self.employee).exists())

    def test_hr_can_bulk_mark(self):
        self.client.force_login(self.hr)
        response = self.client.post(reverse('attendance:bulk_mark'), {
            'date': self.today,
            'employees': [self.employee.pk],
            'status': 'P'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Attendance.objects.count(), 1)

    # --- Leave Tests ---
    def test_leave_approval_flow(self):
        leave = LeaveRequest.objects.create(
            employee=self.employee,
            leave_type='VL',  # Vacation Leave
            start_date=self.today,
            end_date=self.today + datetime.timedelta(days=3),
            reason="Vacation"
        )
        self.client.force_login(self.hr)
        response = self.client.post(reverse('attendance:leave_approve', args=[leave.pk]))
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'A')
        self.assertEqual(leave.approved_by, self.hr)

    def test_leave_balance_validation(self):
        # Use Sick Leave 'SL' to trigger sick leave balance validation
        form = LeaveRequestForm(data={
            'leave_type': 'SL',
            'start_date': self.today,
            'end_date': self.today + datetime.timedelta(days=10),
            'reason': "Test sick leave balance"
        }, employee=self.employee)
        self.assertFalse(form.is_valid())
        self.assertIn("Insufficient sick leave balance", str(form.errors))


class BulkAttendanceTests(TestCase):
    def setUp(self):
        self.hr = CustomUser.objects.create_user(username='hr', password='testpass123', role='HR')
        self.employee1 = CustomUser.objects.create_user(username='emp1', password='testpass123', role='Employee')
        self.employee2 = CustomUser.objects.create_user(username='emp2', password='testpass123', role='Employee')

    def test_hr_can_bulk_mark(self):
        self.client.force_login(self.hr)
        today = timezone.now().date()
        response = self.client.post(reverse('attendance:bulk_mark'), {
            'date': today,
            'employees': [self.employee1.pk, self.employee2.pk],
            'status': 'P'
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Attendance.objects.count(), 2)
        self.assertTrue(Attendance.objects.filter(employee=self.employee1, status='P').exists())
