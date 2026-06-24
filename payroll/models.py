from django.db import models
from django.conf import settings
from django.utils import timezone
from employees.models import Employee


class Payroll(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    pay_period_start = models.DateField()
    pay_period_end = models.DateField()
    basic_salary = models.DecimalField(max_digits=10, decimal_places=2)
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    overtime_rate = models.DecimalField(max_digits=5, decimal_places=2, default=1.5)
    allowances = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deductions = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_salary = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    payment_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False)

    class Meta:
        ordering = ['-pay_period_end']
        verbose_name_plural = 'Payroll Records'
        unique_together = ['employee', 'pay_period_start', 'pay_period_end']

    def save(self, *args, **kwargs):
        # Calculate overtime pay
        overtime_pay = self.overtime_hours * self.overtime_rate * (self.basic_salary / 160)
        
        # Calculate gross salary
        gross_salary = self.basic_salary + overtime_pay + self.allowances
        
        # Calculate total deductions
        total_deductions = self.deductions + self.tax
        
        # Calculate net salary
        self.net_salary = gross_salary - total_deductions
        
        super().save(*args, **kwargs)

    @property
    def overtime_amount(self):
        return self.overtime_hours * self.overtime_rate * (self.basic_salary / 160)
    
    @property
    def gross_salary(self):
        return self.basic_salary + self.overtime_amount + self.allowances
    
    @property
    def total_deductions(self):
        return self.deductions + self.tax

    def get_payslip_filename(self):
        return f"payslip_{self.id}_{self.employee.user.get_full_name().replace(' ', '_')}.pdf"

    def __str__(self):
        return f"{self.employee} - {self.pay_period_start} to {self.pay_period_end}"


class SalaryComponent(models.Model):
    COMPONENT_TYPES = (
        ('ALLOWANCE', 'Allowance'),
        ('DEDUCTION', 'Deduction'),
    )
    name = models.CharField(max_length=100)
    component_type = models.CharField(max_length=10, choices=COMPONENT_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_percentage = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class PayrollApproval(models.Model):
    payroll = models.OneToOneField(Payroll, on_delete=models.CASCADE, related_name='approval')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    approved_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Approval for {self.payroll}"
