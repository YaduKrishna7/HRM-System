from django.contrib import admin
from .models import Payroll, SalaryComponent

# Register your models here.

@admin.register(Payroll)
class PayrollAdmin(admin.ModelAdmin):
    list_display = ('employee', 'pay_period_start', 'pay_period_end', 'net_salary', 'is_paid', 'created_at')
    list_filter = ('is_paid', 'pay_period_start', 'pay_period_end')
    search_fields = ('employee__user__username', 'employee__employee_id')

@admin.register(SalaryComponent)
class SalaryComponentAdmin(admin.ModelAdmin):
    list_display = ('name', 'component_type', 'amount', 'is_percentage')
    list_filter = ('component_type',)
    search_fields = ('name',)

