from django import forms
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.forms import DateInput, TimeInput

from .models import Attendance, LeaveRequest
from accounts.models import CustomUser


class AttendanceForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if self.user and self.user.role == 'EMP':
            self.fields['employee'].widget = forms.HiddenInput()
            self.fields['employee'].queryset = CustomUser.objects.filter(pk=self.user.pk)
            self.fields['employee'].initial = self.user.pk
        elif self.user and self.user.role in ['HR', 'ADMIN']:
            self.fields['employee'].queryset = CustomUser.objects.filter(
                role='Employee',
                termination_date__isnull=True
            )

        self.fields['date'].initial = timezone.now().date()
        self.fields['date'].widget.attrs['max'] = timezone.now().date().strftime('%Y-%m-%d')

    class Meta:
        model = Attendance
        fields = ['employee', 'date', 'check_in', 'check_out', 'status', 'notes']
        widgets = {
            'date': DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'check_in': TimeInput(attrs={
                'type': 'time',
                'class': 'form-control'
            }),
            'check_out': TimeInput(attrs={
                'type': 'time',
                'class': 'form-control'
            }),
            'status': forms.Select(attrs={
                'class': 'form-select'
            }),
            'notes': forms.Textarea(attrs={
                'rows': 3,
                'class': 'form-control',
                'placeholder': 'Optional notes...'
            })
        }

    def clean(self):
        cleaned_data = super().clean()
        employee = cleaned_data.get('employee')
        date = cleaned_data.get('date')
        check_in = cleaned_data.get('check_in')
        check_out = cleaned_data.get('check_out')

        if employee and date:
            if LeaveRequest.objects.filter(
                employee=employee,
                start_date__lte=date,
                end_date__gte=date,
                status='A'
            ).exists():
                raise ValidationError("Cannot mark attendance for an employee on approved leave")

        if check_out and check_in and check_out <= check_in:
            raise ValidationError("Check-out time must be after check-in time")

        return cleaned_data


class LeaveRequestForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.employee = kwargs.pop('employee', None)
        super().__init__(*args, **kwargs)

        self.fields['start_date'].widget.attrs['min'] = timezone.now().date().strftime('%Y-%m-%d')
        self.fields['end_date'].widget.attrs['min'] = timezone.now().date().strftime('%Y-%m-%d')

    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'start_date', 'end_date', 'reason']
        widgets = {
            'start_date': DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'end_date': DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'reason': forms.Textarea(attrs={
                'rows': 4,
                'class': 'form-control',
                'placeholder': 'Explain the reason for your leave...'
            }),
            'leave_type': forms.Select(attrs={
                'class': 'form-select'
            })
        }

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        leave_type = cleaned_data.get('leave_type')

        if start_date and end_date:
            if end_date < start_date:
                raise ValidationError("End date cannot be before start date")

            # Example sick leave balance check if needed:
            # if leave_type == 'SL' and self.employee.sick_leave_balance < (end_date - start_date).days + 1:
            #     raise ValidationError("Insufficient sick leave balance")

        return cleaned_data


class AttendanceBulkForm(forms.Form):
    date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'max': timezone.now().date().strftime('%Y-%m-%d')
        }),
        initial=timezone.now().date()
    )
    employees = forms.ModelMultipleChoiceField(
        queryset=CustomUser.objects.filter(role='Employee', termination_date__isnull=True),
        widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': '10'}),
        required=True
    )
    status = forms.ChoiceField(
        choices=Attendance.STATUS_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='P'
    )

    def clean(self):
        cleaned_data = super().clean()
        date = cleaned_data.get('date')
        employees = cleaned_data.get('employees')

        if date and employees:
            on_leave_employees = [emp for emp in employees if LeaveRequest.objects.filter(
                employee=emp,
                start_date__lte=date,
                end_date__gte=date,
                status='A'
            ).exists()]
            if on_leave_employees:
                raise ValidationError(
                    f"Cannot mark attendance for employees on leave: {', '.join(str(e) for e in on_leave_employees)}"
                )
        return cleaned_data

    def save(self):
        date = self.cleaned_data['date']
        employees = self.cleaned_data['employees']
        status = self.cleaned_data['status']

        attendances = []
        for employee in employees:
            att, _ = Attendance.objects.update_or_create(
                employee=employee,
                date=date,
                defaults={'status': status}
            )
            attendances.append(att)
        return attendances
