from django import forms
from .models import Payroll


class PayrollForm(forms.ModelForm):
    class Meta:
        model = Payroll
        fields = [
            'employee',
            'pay_period_start',
            'pay_period_end',
            'basic_salary',
            'overtime_hours',
            'overtime_rate',
            'allowances',
            'deductions',
            'tax',
            'is_paid',
            'payment_date'
        ]
        widgets = {
            'employee': forms.Select(attrs={'class': 'form-control'}),
            'pay_period_start': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'pay_period_end': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'basic_salary': forms.NumberInput(attrs={'class': 'form-control'}),
            'overtime_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'overtime_rate': forms.NumberInput(attrs={'class': 'form-control'}),
            'allowances': forms.NumberInput(attrs={'class': 'form-control'}),
            'deductions': forms.NumberInput(attrs={'class': 'form-control'}),
            'tax': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_paid': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'payment_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }


class PayrollSearchForm(forms.Form):
    search = forms.CharField(
        required=False,
        label='Search',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Search by employee or ID'})
    )

    is_paid = forms.TypedChoiceField(
        required=False,
        label='Payment Status',
        choices=[
            ('', 'All'),
            ('true', 'Paid'),
            ('false', 'Unpaid'),
        ],
        coerce=lambda x: x == 'true',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    date_from = forms.DateField(
        required=False,
        label='From Date',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )

    date_to = forms.DateField(
        required=False,
        label='To Date',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
