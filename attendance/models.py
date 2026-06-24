from django.db import models
from django.utils import timezone
from django.urls import reverse
from accounts.models import CustomUser  # Assuming your user model is CustomUser
import datetime
from django.core.exceptions import ValidationError


class Attendance(models.Model):
    STATUS_CHOICES = [
        ('P', 'Present'),
        ('A', 'Absent'),
        ('L', 'Late'),
        ('H', 'Half Day'),
        ('O', 'On Leave'),
    ]

    employee = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(default=timezone.now)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default='P')
    notes = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    location = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', 'employee__first_name']
        unique_together = ['employee', 'date']
        verbose_name_plural = 'Attendance Records'
        indexes = [
            models.Index(fields=['date', 'status']),
        ]

    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.date} ({self.get_status_display()})"

    def get_absolute_url(self):
        return reverse('attendance:detail', kwargs={'pk': self.pk})

    @property
    def hours_worked(self):
        if self.check_in and self.check_out:
            delta = datetime.datetime.combine(self.date, self.check_out) - \
                    datetime.datetime.combine(self.date, self.check_in)
            return round(delta.total_seconds() / 3600, 2)
        return 0

    def is_on_leave(self, date=None):
        if not date:
            date = self.date
        return LeaveRequest.objects.filter(
            employee=self.employee,
            start_date__lte=date,
            end_date__gte=date,
            status='A'  # Approved leaves
        ).exists()


class LeaveRequest(models.Model):
    LEAVE_TYPE_CHOICES = [
        ('SL', 'Sick Leave'),
        ('VL', 'Vacation Leave'),
        ('ML', 'Maternity Leave'),
        ('PL', 'Paternity Leave'),
        ('CL', 'Casual Leave'),
    ]

    STATUS_CHOICES = [
        ('P', 'Pending'),
        ('A', 'Approved'),
        ('R', 'Rejected'),
    ]

    employee = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.CharField(max_length=2, choices=LEAVE_TYPE_CHOICES)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default='P')
    approved_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_leaves'
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date']
        verbose_name_plural = 'Leave Requests'
        indexes = [
            models.Index(fields=['start_date', 'status']),
        ]

    def __str__(self):
        return f"{self.employee.get_full_name()} - {self.get_leave_type_display()} ({self.start_date} to {self.end_date})"

    def get_absolute_url(self):
        return reverse('attendance:leave_detail', kwargs={'pk': self.pk})

    @property
    def duration(self):
        return (self.end_date - self.start_date).days + 1

    def clean(self):
        if self.end_date < self.start_date:
            raise ValidationError("End date cannot be before start date")

        if self.status == 'A' and not self.approved_by:
            raise ValidationError("Approved leaves must have an approver")
