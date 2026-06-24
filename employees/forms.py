from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth import get_user_model
from .models import Department, Employee, EmployeeDocument
from django.core.validators import FileExtensionValidator

User = get_user_model()

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'budget': forms.NumberInput(attrs={'step': '0.01'}),
        }

    def clean_budget(self):
        budget = self.cleaned_data.get('budget')
        if budget is not None and budget < 0:
            raise ValidationError("Budget cannot be negative")
        return budget

class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['user', 'department', 'position', 'employment_type', 'salary', 
                 'hire_date', 'termination_date', 'photo', 'emergency_contact', 
                 'emergency_phone', 'bank_name', 'bank_account']
        widgets = {
            'hire_date': forms.DateInput(attrs={'type': 'date'}),
            'termination_date': forms.DateInput(attrs={'type': 'date'}),
            'salary': forms.NumberInput(attrs={'step': '0.01'}),
            'photo': forms.FileInput(attrs={'accept': 'image/*'}),
        }

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        
        if self.instance and self.instance.pk:
            self.fields['user'].disabled = True
        else:
            self.fields['user'].queryset = User.objects.filter(employee_profile__isnull=True)

    def clean_salary(self):
        salary = self.cleaned_data.get('salary')
        employment_type = self.cleaned_data.get('employment_type')

        if salary and salary <= 0:
            raise ValidationError("Salary must be positive")

        if employment_type == 'IN' and salary and salary > 1000:
            raise ValidationError("Intern salary cannot exceed $1000")

        return salary

    def clean_termination_date(self):
        termination_date = self.cleaned_data.get('termination_date')
        hire_date = self.cleaned_data.get('hire_date')

        if termination_date and hire_date and termination_date < hire_date:
            raise ValidationError("Termination date cannot be before hire date")

        return termination_date

    def save(self, commit=True):
        employee = super().save(commit=False)
        if not employee.pk and self.request:
            employee.created_by = self.request.user
        if commit:
            employee.save()
        return employee

class EmployeeDocumentForm(forms.ModelForm):
    class Meta:
        model = EmployeeDocument
        fields = ['employee', 'document_type', 'file', 'description']
        widgets = {
            'file': forms.FileInput(attrs={'accept': '.pdf,.doc,.docx'})
        }

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            if file.size > 5 * 1024 * 1024:  # 5MB limit
                raise ValidationError("File too large (max 5MB)")
        return file

class EmployeeSearchForm(forms.Form):
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search by name or ID...'
        })
    )
    department = forms.ModelChoiceField(
        queryset=Department.objects.all(),
        required=False,
        empty_label="All Departments"
    )
    employment_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Employee.EMPLOYMENT_TYPE_CHOICES,
        required=False
    )
    is_active = forms.BooleanField(
        required=False,
        initial=True,
        label='Active Only'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['department'].queryset = Department.objects.order_by('name')

class EmployeeSelfServiceForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = [
            'photo',
            'address',
            'emergency_contact',
            'emergency_phone',
            'bank_name',
            'bank_account'
        ]
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
            'photo': forms.FileInput(attrs={'accept': 'image/*'})
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].required = False