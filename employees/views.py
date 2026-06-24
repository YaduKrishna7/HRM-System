from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from dateutil.relativedelta import relativedelta
import csv

from .models import Department, Employee, EmployeeDocument
from .forms import (
    DepartmentForm, EmployeeForm, EmployeeDocumentForm,
    EmployeeSearchForm, EmployeeSelfServiceForm
)
from utils.decorators import role_required


# -------------------------
# Department Views
# -------------------------
@method_decorator([login_required, role_required(['HR', 'ADMIN'])], name='dispatch')
class DepartmentListView(ListView):
    model = Department
    template_name = 'employees/department_list.html'
    context_object_name = 'departments'
    paginate_by = 10
    ordering = ['name']

@method_decorator([login_required, role_required(['HR', 'ADMIN'])], name='dispatch')
class DepartmentCreateView(CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'employees/department_form.html'
    success_url = reverse_lazy('employees:department_list')

    def form_valid(self, form):
        messages.success(self.request, "Department created successfully")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Error creating department. Please check the form.")
        return super().form_invalid(form)

@method_decorator([login_required, role_required(['HR', 'ADMIN'])], name='dispatch')
class DepartmentUpdateView(UpdateView):
    model = Department
    form_class = DepartmentForm
    template_name = 'employees/department_form.html'
    success_url = reverse_lazy('employees:department_list')

    def form_valid(self, form):
        messages.success(self.request, "Department updated successfully")
        return super().form_valid(form)

@method_decorator([login_required, role_required(['ADMIN'])], name='dispatch')
class DepartmentDeleteView(DeleteView):
    model = Department
    template_name = 'employees/department_confirm_delete.html'
    success_url = reverse_lazy('employees:department_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, "Department deleted successfully")
        return super().delete(request, *args, **kwargs)


# -------------------------
# Employee Views
# -------------------------
@method_decorator([login_required], name='dispatch')
class EmployeeListView(ListView):
    model = Employee
    template_name = 'employees/employee_list.html'
    context_object_name = 'employees'
    paginate_by = 20

    def get_queryset(self):
        queryset = super().get_queryset().select_related('user', 'department')
        form = EmployeeSearchForm(self.request.GET or None)

        if form.is_valid():
            data = form.cleaned_data
            if data['search']:
                queryset = queryset.filter(
                    Q(user__first_name__icontains=data['search']) |
                    Q(user__last_name__icontains=data['search']) |
                    Q(employee_id__icontains=data['search']) |
                    Q(position__icontains=data['search'])
                )
            if data['department']:
                queryset = queryset.filter(department=data['department'])
            if data['employment_type']:
                queryset = queryset.filter(employment_type=data['employment_type'])
            if 'is_active' in data:
                if data['is_active']:
                    queryset = queryset.filter(termination_date__isnull=True)
                else:
                    queryset = queryset.filter(termination_date__isnull=False)

        return queryset.order_by('user__last_name', 'user__first_name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = EmployeeSearchForm(self.request.GET or None)
        context['total_employees'] = self.get_queryset().count()
        return context


@method_decorator([login_required, role_required(['HR', 'ADMIN','EMP'])], name='dispatch')
class EmployeeCreateView(CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'employees/employee_form.html'
    success_url = reverse_lazy('employees:employee_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        try:
            employee = form.save(commit=False)
            employee.created_by = self.request.user
            employee.save()
            messages.success(self.request, f"Employee {employee.user.get_full_name()} created successfully")
            return redirect(self.success_url)
        except Exception as e:
            messages.error(self.request, f"Error creating employee: {str(e)}")
            return self.form_invalid(form)


@method_decorator([login_required, role_required(['HR', 'ADMIN','EMP'])], name='dispatch')
class EmployeeUpdateView(UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = 'employees/employee_form.html'
    success_url = reverse_lazy('employees:employee_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f"Employee {form.instance.user.get_full_name()} updated successfully")
        return response


@method_decorator([login_required], name='dispatch')
class EmployeeDetailView(DetailView):
    model = Employee
    template_name = 'employees/employee_detail.html'
    context_object_name = 'employee'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        employee = self.object
        
        # Calculate tenure
        delta = relativedelta(timezone.now().date(), employee.hire_date)
        tenure = f"{delta.years}y {delta.months}m"

        salary = employee.salary if employee.salary is not None else 0
        formatted_salary = f"${salary:,.2f}"
        
        context.update({
            'documents': employee.documents.all().order_by('-uploaded_at'),
            'leave_balances': self.get_leave_balances(employee),
            'payslips': self.get_payslips(employee),
            'tenure': tenure,
            'formatted_salary': formatted_salary,
            'can_edit': self.request.user.role in ['HR', 'ADMIN'] or 
                       self.request.user == employee.user
        })
        return context

    def get_leave_balances(self, employee):
        # TODO: Replace with actual leave balance calculation
        return {
            'Vacation': 12,
            'Sick Leave': 5,
            'Personal': 3
        }

    def get_payslips(self, employee):
        salary = employee.salary if employee.salary is not None else 0
        return [
            {'month': timezone.now().strftime('%B %Y'), 'amount': f"${salary:,.2f}", 'status': 'Paid'}
        ]


@method_decorator([login_required, role_required(['ADMIN'])], name='dispatch')
class EmployeeDeleteView(DeleteView):
    model = Employee
    template_name = 'employees/employee_confirm_delete.html'
    success_url = reverse_lazy('employees:employee_list')

    def delete(self, request, *args, **kwargs):
        employee = self.get_object()
        messages.success(request, f"Employee {employee.user.get_full_name()} deleted successfully")
        return super().delete(request, *args, **kwargs)


# -------------------------
# Document Views
# -------------------------
@method_decorator([login_required, role_required(['HR', 'ADMIN'])], name='dispatch')
class EmployeeDocumentCreateView(CreateView):
    model = EmployeeDocument
    form_class = EmployeeDocumentForm
    template_name = 'employees/document_form.html'

    def get_success_url(self):
        return reverse_lazy('employees:employee_detail', kwargs={'pk': self.kwargs['employee_id']})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['employee'] = get_object_or_404(Employee, pk=self.kwargs['employee_id'])
        return context

    def form_valid(self, form):
        form.instance.employee_id = self.kwargs['employee_id']
        form.instance.uploaded_by = self.request.user
        messages.success(self.request, "Document uploaded successfully")
        return super().form_valid(form)


@method_decorator([login_required, role_required(['HR', 'ADMIN'])], name='dispatch')
class EmployeeDocumentDeleteView(DeleteView):
    model = EmployeeDocument
    template_name = 'employees/document_confirm_delete.html'

    def get_success_url(self):
        return reverse_lazy('employees:employee_detail', kwargs={'pk': self.object.employee_id})

    def delete(self, request, *args, **kwargs):
        messages.success(request, "Document deleted successfully")
        return super().delete(request, *args, **kwargs)


# -------------------------
# Export View
# -------------------------
@login_required
@role_required(['HR', 'ADMIN'])
def export_employees(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="employees_export_%s.csv"' % timezone.now().strftime('%Y%m%d')
    
    writer = csv.writer(response)
    writer.writerow([
        'Employee ID', 'Full Name', 'Department', 'Position',
        'Employment Type', 'Salary', 'Hire Date', 'Status'
    ])
    
    employees = Employee.objects.select_related('user', 'department').all()
    
    for emp in employees:
        writer.writerow([
            emp.employee_id,
            emp.user.get_full_name(),
            emp.department.name if emp.department else '',
            emp.position,
            emp.get_employment_type_display(),
            emp.salary if emp.salary is not None else 0,
            emp.hire_date.strftime('%Y-%m-%d'),
            'Active' if emp.is_active else 'Inactive'
        ])
    
    return response


# -------------------------
# Self-Service View
# -------------------------
@method_decorator([login_required], name='dispatch')
class EmployeeSelfServiceView(UpdateView):
    model = Employee
    form_class = EmployeeSelfServiceForm
    template_name = 'employees/self_service.html'

    def get_object(self):
        return self.request.user.employee_profile

    def form_valid(self, form):
        messages.success(self.request, "Your profile has been updated!")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('employees:self_service')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        salary = self.object.salary if self.object.salary is not None else 0
        context['formatted_salary'] = f"${salary:,.2f}"
        return context


# -------------------------
# AJAX/API Views
# -------------------------
@login_required
def get_employee_details(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    data = {
        'full_name': employee.user.get_full_name(),
        'position': employee.position,
        'department': employee.department.name if employee.department else '',
        'employment_type': employee.get_employment_type_display(),
        'hire_date': employee.hire_date.strftime('%Y-%m-%d'),
        'status': 'Active' if employee.is_active else 'Inactive'
    }
    return JsonResponse(data)
