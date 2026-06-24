from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Sum, Avg, Count
from django.db.models.functions import ExtractMonth
from django.utils import timezone
from django.contrib import messages
import csv
import json
from django.utils.safestring import mark_safe

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO

from utils.decorators import role_required
from .models import Payroll
from .forms import PayrollForm, PayrollSearchForm


@login_required
@role_required(['ADMIN', 'HR'])
def payroll_list(request):
    if request.user.role in ['HR', 'ADMIN']:
        payrolls = Payroll.objects.all()
    else:
        payrolls = Payroll.objects.filter(employee__user=request.user)

    search_form = PayrollSearchForm(request.GET or None)
    if search_form.is_valid():
        employee = search_form.cleaned_data.get('employee')
        pay_period_start = search_form.cleaned_data.get('pay_period_start')
        pay_period_end = search_form.cleaned_data.get('pay_period_end')

        if employee:
            payrolls = payrolls.filter(employee=employee)
        if pay_period_start:
            payrolls = payrolls.filter(pay_period_start__gte=pay_period_start)
        if pay_period_end:
            payrolls = payrolls.filter(pay_period_end__lte=pay_period_end)

    # Calculate totals for all filtered payrolls
    total_net_salary = payrolls.aggregate(total=Sum('net_salary'))['total'] or 0
    total_paid = payrolls.filter(is_paid=True).aggregate(total=Sum('net_salary'))['total'] or 0
    avg_net_salary = payrolls.aggregate(avg=Avg('net_salary'))['avg'] or 0
    pending_payments = payrolls.filter(is_paid=False).count()

    # Pagination: 25 payrolls per page
    paginator = Paginator(payrolls, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Calculate total net salary on current page
    page_total = sum(p.net_salary for p in page_obj.object_list)

    context = {
        'payrolls': page_obj,
        'search_form': search_form,
        'total_net_salary': total_net_salary,
        'total_paid': total_paid,
        'avg_net_salary': avg_net_salary,
        'pending_payments': pending_payments,
        'page_total': page_total,
    }
    return render(request, 'payroll/payroll_list.html', context)


@login_required
@role_required(['ADMIN', 'HR'])
def payroll_detail(request, pk):
    payroll = get_object_or_404(Payroll, pk=pk)
    if request.user.role not in ['HR', 'ADMIN'] and payroll.employee.user != request.user:
        messages.error(request, "You do not have permission to view this payroll.")
        return redirect('payroll:payroll_list')

    context = {'payroll': payroll}
    return render(request, 'payroll/payroll_detail.html', context)


@login_required
@role_required(['ADMIN', 'HR'])
def payroll_create(request):
    if request.method == 'POST':
        form = PayrollForm(request.POST)
        if form.is_valid():
            payroll = form.save(commit=False)
            payroll.created_by = request.user
            payroll.save()
            messages.success(request, "Payroll record created successfully.")
            return redirect('payroll:payroll_detail', pk=payroll.pk)
    else:
        form = PayrollForm()

    return render(request, 'payroll/payroll_form.html', {'form': form})


@login_required
@role_required(['ADMIN', 'HR'])
def payroll_update(request, pk):
    payroll = get_object_or_404(Payroll, pk=pk)
    if request.method == 'POST':
        form = PayrollForm(request.POST, instance=payroll)
        if form.is_valid():
            payroll = form.save(commit=False)
            payroll.updated_by = request.user
            payroll.save()
            messages.success(request, "Payroll record updated successfully.")
            return redirect('payroll:payroll_detail', pk=payroll.pk)
    else:
        form = PayrollForm(instance=payroll)

    return render(request, 'payroll/payroll_form.html', {'form': form})


@login_required
@role_required(['ADMIN', 'HR'])
def payroll_delete(request, pk):
    payroll = get_object_or_404(Payroll, pk=pk)
    if request.method == 'POST':
        payroll.delete()
        messages.success(request, "Payroll record deleted.")
        return redirect('payroll:payroll_list')
    return render(request, 'payroll/payroll_confirm_delete.html', {'payroll': payroll})


@login_required
@role_required(['ADMIN', 'HR'])
def generate_payslip_pdf(request, pk):
    payroll = get_object_or_404(Payroll, pk=pk)
    if request.user.role not in ['HR', 'ADMIN'] and payroll.employee.user != request.user:
        messages.error(request, "You do not have permission to download this payslip.")
        return redirect('payroll:payroll_list')

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"Payslip for {payroll.employee.user.get_full_name()}", styles['Title']))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Pay Period: {payroll.pay_period_start} to {payroll.pay_period_end}", styles['Normal']))
    elements.append(Spacer(1, 12))

    data = [
        ['Basic Salary', f"{payroll.basic_salary}"],
        ['Overtime Hours', f"{payroll.overtime_hours}"],
        ['Overtime Rate', f"{payroll.overtime_rate}"],
        ['Overtime Amount', f"{payroll.overtime_amount:.2f}"],
        ['Allowances', f"{payroll.allowances}"],
        ['Deductions', f"{payroll.deductions}"],
        ['Tax', f"{payroll.tax}"],
        ['Net Salary', f"{payroll.net_salary:.2f}"],
        ['Payment Date', payroll.payment_date.strftime("%Y-%m-%d") if payroll.payment_date else "Not paid yet"],
    ]

    table = Table(data, colWidths=[150, 150])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), '#d3d3d3'),
        ('TEXTCOLOR', (0, 0), (-1, 0), 'black'),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),

        ('BACKGROUND', (0, 1), (-1, -1), 'white'),
        ('GRID', (0, 0), (-1, -1), 1, 'black'),
    ]))
    elements.append(table)
    doc.build(elements)

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename={payroll.get_payslip_filename()}'
    return response


@login_required
@role_required(['ADMIN', 'HR'])
def payroll_report(request):
    year = request.GET.get('year')
    if year:
        try:
            year = int(year)
        except ValueError:
            year = timezone.now().year
    else:
        year = timezone.now().year

    payrolls = Payroll.objects.filter(pay_period_start__year=year)

    # Aggregate total net salary paid per month
    monthly_salary = payrolls.annotate(
        month=ExtractMonth('pay_period_start')
    ).values('month').annotate(
        total_net=Sum('net_salary')
    ).order_by('month')

    # Prepare monthly data list for all 12 months, default 0 if no data
    monthly_data_dict = [0] * 12
    for item in monthly_salary:
        month_index = item['month'] - 1  # convert 1-based to 0-based index
        monthly_data_dict[month_index] = float(item['total_net'])

    # Safe JSON to pass to template for Chart.js
    monthly_data_json = mark_safe(json.dumps(monthly_data_dict))

    # Count payroll records per employee
    employee_counts = payrolls.values('employee__user__username').annotate(
        count=Count('id')
    ).order_by('-count')

    # Additional stats
    total_paid = payrolls.filter(is_paid=True).aggregate(
        total=Sum('net_salary')
    )['total'] or 0

    avg_net_salary = payrolls.aggregate(
        avg=Avg('net_salary')
    )['avg'] or 0

    pending_payments = payrolls.filter(is_paid=False).count()

    context = {
        'year': year,
        'monthly_salary': monthly_salary,
        'employee_counts': employee_counts,
        'total_paid': total_paid,
        'avg_net_salary': avg_net_salary,
        'pending_payments': pending_payments,
        'monthly_data_json': monthly_data_json,  # For Chart.js
    }
    return render(request, 'payroll/payroll_report.html', context)


@login_required
@role_required(['ADMIN', 'HR'])
def export_payroll(request):
    payrolls = Payroll.objects.all()

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="payroll_export.csv"'

    writer = csv.writer(response)
    writer.writerow(['Employee', 'Pay Period Start', 'Pay Period End', 'Net Salary', 'Is Paid'])

    for p in payrolls:
        writer.writerow([p.employee.user.get_full_name(), p.pay_period_start, p.pay_period_end, p.net_salary, p.is_paid])

    return response


@login_required
@role_required(['ADMIN', 'HR'])
def bulk_mark_paid(request):
    if request.method == 'POST':
        payroll_ids = request.POST.getlist('payroll_ids')
        Payroll.objects.filter(id__in=payroll_ids).update(is_paid=True, payment_date=timezone.now())
        messages.success(request, f"{len(payroll_ids)} payroll records marked as paid.")
    return redirect('payroll:payroll_list')


@login_required
@role_required(['ADMIN', 'HR'])
def bulk_delete(request):
    if request.method == 'POST':
        payroll_ids = request.POST.getlist('payroll_ids')
        count = Payroll.objects.filter(id__in=payroll_ids).delete()[0]
        messages.success(request, f"{count} payroll records deleted successfully.")
    return redirect('payroll:payroll_list')

@login_required
@role_required(['ADMIN', 'HR'])
def mark_as_paid(request, pk):
    payroll = get_object_or_404(Payroll, pk=pk)
    payroll.is_paid = True
    payroll.payment_date = timezone.now()
    payroll.save()
    messages.success(request, f"Payroll record for {payroll.employee.user.get_full_name()} marked as paid.")
    return redirect('payroll:payroll_detail', pk=pk)
