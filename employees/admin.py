from django.contrib import admin
from django.http import HttpResponse
import csv
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from django.db.models import Count, Sum, Q

from .models import Department, Employee, EmployeeDocument, EmployeeHistory
from .forms import EmployeeForm


class IsActiveFilter(admin.SimpleListFilter):
    title = _('Active status')
    parameter_name = 'is_active'

    def lookups(self, request, model_admin):
        return (
            ('active', _('Active')),
            ('inactive', _('Inactive')),
        )

    def queryset(self, request, queryset):
        if self.value() == 'active':
            return queryset.filter(
                Q(termination_date__isnull=True) | Q(termination_date__gt=timezone.now().date())
            )
        if self.value() == 'inactive':
            return queryset.exclude(
                Q(termination_date__isnull=True) | Q(termination_date__gt=timezone.now().date())
            )
        return queryset


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'employee_count', 'salary_expenditure')
    search_fields = ('name', 'location')
    list_filter = ('manager',)
    readonly_fields = ('employee_count', 'average_salary', 'salary_expenditure')
    fieldsets = (
        (None, {
            'fields': ('name', 'description', 'location', 'manager')
        }),
        ('Financials', {
            'fields': ('budget', 'salary_expenditure', 'average_salary')
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
    employee_count_annotated=Count('employees'),
    salary_expenditure_annotated=Sum('employees__salary')  # ✅ safe
)

        

    

    def employee_count(self, obj):
        return obj.employee_count
    employee_count.admin_order_field = 'employee_count'

    def salary_expenditure(self, obj):
        return f"${obj.salary_expenditure:,.2f}" if obj.salary_expenditure else "-"
    salary_expenditure.admin_order_field = 'salary_expenditure'


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    form = EmployeeForm
    list_display = ('employee_id', 'full_name', 'department', 'position', 'employment_type', 'salary', 'is_active')
    list_filter = ('department', 'employment_type', IsActiveFilter)  # Use custom filter here
    search_fields = ('employee_id', 'user__first_name', 'user__last_name', 'position')
    readonly_fields = ('employee_id', 'created_at', 'updated_at')
    list_select_related = ('user', 'department')
    actions = ['export_as_csv', 'deactivate_employees']
    fieldsets = (
        ('Personal Info', {
            'fields': ('user', 'employee_id', 'photo')
        }),
        ('Employment Details', {
            'fields': ('department', 'position', 'employment_type', 'hire_date', 'termination_date')
        }),
        ('Financial Info', {
            'fields': ('salary', 'bank_name', 'bank_account'),
            'classes': ('collapse',)
        }),
        ('Emergency Contact', {
            'fields': ('emergency_contact', 'emergency_phone'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        }),
    )

    def full_name(self, obj):
        return obj.user.get_full_name()
    full_name.admin_order_field = 'user__last_name'

    def is_active(self, obj):
        return obj.is_active
    is_active.boolean = True

    def export_as_csv(self, request, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="employees.csv"'

        writer = csv.writer(response)
        writer.writerow([
            'Employee ID', 'Name', 'Department', 'Position',
            'Employment Type', 'Salary', 'Hire Date', 'Status'
        ])

        for emp in queryset:
            writer.writerow([
                emp.employee_id,
                emp.user.get_full_name(),
                emp.department.name if emp.department else '',
                emp.position,
                emp.get_employment_type_display(),
                emp.salary,
                emp.hire_date.strftime('%Y-%m-%d'),
                'Active' if emp.is_active else 'Inactive'
            ])

        return response
    export_as_csv.short_description = "Export Selected as CSV"

    def deactivate_employees(self, request, queryset):
        updated = queryset.update(termination_date=timezone.now().date())
        self.message_user(request, f"{updated} employees deactivated")
    deactivate_employees.short_description = "Deactivate selected employees"

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = ('employee', 'document_type', 'uploaded_at')
    list_filter = ('document_type',)
    search_fields = ('employee__user__first_name', 'employee__user__last_name')
    readonly_fields = ('uploaded_at',)


@admin.register(EmployeeHistory)
class EmployeeHistoryAdmin(admin.ModelAdmin):
    list_display = ('employee', 'action', 'changed_field', 'changed_by', 'timestamp')
    list_filter = ('action', 'timestamp')
    readonly_fields = ('employee', 'action', 'changed_by', 'changed_field', 'old_value', 'new_value')



