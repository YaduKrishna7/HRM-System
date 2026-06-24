from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, CreateView, DetailView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.utils import timezone
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db import transaction
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

import logging
from ipware import get_client_ip

from accounts.models import CustomUser
from .models import Attendance, LeaveRequest
from .forms import AttendanceForm, LeaveRequestForm, AttendanceBulkForm
from utils.decorators import role_required

logger = logging.getLogger(__name__)


class RoleRequiredMixin(UserPassesTestMixin):
    allowed_roles = []
    permission_denied_message = "You do not have permission to access this page."

    def test_func(self):
        return self.request.user.role in self.allowed_roles

    def handle_no_permission(self):
        messages.error(self.request, self.permission_denied_message)
        return redirect('dashboard')


# ----------- ATTENDANCE VIEWS -----------

class AttendanceListView(LoginRequiredMixin, RoleRequiredMixin, ListView):
    model = Attendance
    template_name = 'attendance/attendance_list.html'
    context_object_name = 'attendances'
    paginate_by = 20
    allowed_roles = ['HR', 'ADMIN', 'EMP']

    def get_queryset(self):
        queryset = super().get_queryset().select_related('employee')

        if self.request.user.role not in ['HR', 'ADMIN']:
            queryset = queryset.filter(employee=self.request.user)

        filters = {
            'employee_id': self.request.GET.get('employee'),
            'date__gte': self.request.GET.get('date_from'),
            'date__lte': self.request.GET.get('date_to'),
            'status': self.request.GET.get('status'),
        }
        filters = {k: v for k, v in filters.items() if v}

        return queryset.filter(**filters).order_by('-date', 'employee__first_name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.role in ['HR', 'ADMIN']:
            context['employees'] = CustomUser.objects.filter(role='Employee')
        context['selected_employee'] = self.request.GET.get('employee')
        context['selected_status'] = self.request.GET.get('status')
        context['status_choices'] = Attendance.STATUS_CHOICES
        return context


class AttendanceDetailView(LoginRequiredMixin, RoleRequiredMixin, DetailView):
    model = Attendance
    template_name = 'attendance/attendance_detail.html'
    context_object_name = 'attendance'
    allowed_roles = ['HR', 'ADMIN', 'EMP']


@login_required
@role_required(['HR', 'ADMIN', 'EMP'])
@transaction.atomic
def mark_attendance(request):
    if request.method == 'POST':
        logger.info(f"Attendance form POST data: {request.POST}")
        form = AttendanceForm(request.POST, user=request.user)
        if form.is_valid():
            try:
                attendance = form.save(commit=False)
                if request.user.role == 'EMP':
                    attendance.employee = request.user
                    print(request.user)
                attendance.save()
                messages.success(request, "Attendance saved successfully!")
                return redirect('attendance:list')
            except Exception as e:
                messages.error(request, f"Error saving attendance: {str(e)}")
                logger.error(f"Attendance save error: {str(e)}")
        else:
            messages.error(request, "Invalid form submission. Please check your input.")
            logger.warning(f"Attendance form errors: {form.errors}")
    else:
        form = AttendanceForm(user=request.user)

    return render(request, 'attendance/mark_attendance.html', {
        'form': form,
        'is_employee': request.user.role == 'EMP'
    })


@login_required
@role_required(['HR', 'ADMIN'])
def bulk_mark_attendance(request):
    if request.method == 'POST':
        form = AttendanceBulkForm(request.POST)
        if form.is_valid():
            attendances = form.save()
            messages.success(request, f"Marked attendance for {len(attendances)} employees.")
            return redirect('attendance:list')
    else:
        form = AttendanceBulkForm()

    return render(request, 'attendance/bulk_mark_attendance.html', {'form': form})


@csrf_exempt
@login_required
@require_http_methods(["POST"])
def check_in_out(request):
    try:
        if not valid_location(request):
            return JsonResponse({
                'status': 'error',
                'message': 'Check-in not allowed from this location'
            }, status=403)

        employee = request.user
        today = timezone.now().date()
        now = timezone.now().time()
        ip, _ = get_client_ip(request)

        attendance, created = Attendance.objects.get_or_create(
            employee=employee,
            date=today,
            defaults={
                'check_in': now,
                'status': 'P',
                'ip_address': ip,
            }
        )

        if not created:
            if attendance.check_out:
                return JsonResponse({'status': 'error', 'message': 'Already checked out today'}, status=400)

            attendance.check_out = now
            attendance.ip_address = ip
            attendance.save()
            return JsonResponse({'status': 'checked_out', 'time': now.strftime('%H:%M')})

        return JsonResponse({'status': 'checked_in', 'time': now.strftime('%H:%M')})

    except Exception as e:
        logger.error(f"Check-in/out error: {str(e)}")
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


def valid_location(request):
    """Mock IP-based validation for allowed office locations"""
    ALLOWED_PREFIXES = ['192.168.1.']
    client_ip = get_client_ip(request)[0]
    return any(client_ip.startswith(prefix) for prefix in ALLOWED_PREFIXES)


class AttendanceUpdateView(LoginRequiredMixin, RoleRequiredMixin, UpdateView):
    model = Attendance
    form_class = AttendanceForm
    template_name = 'attendance/mark_attendance.html'
    success_url = reverse_lazy('attendance:list')
    allowed_roles = ['HR', 'ADMIN', 'EMP']

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Attendance updated successfully!")
        return super().form_valid(form)


# ----------- LEAVE VIEWS -----------

class LeaveRequestListView(LoginRequiredMixin, RoleRequiredMixin, ListView):
    model = LeaveRequest
    template_name = 'attendance/leave_list.html'
    context_object_name = 'leaves'
    paginate_by = 15
    allowed_roles = ['HR', 'ADMIN', 'EMP']

    def get_queryset(self):
        queryset = super().get_queryset().select_related('employee', 'approved_by')

        if self.request.user.role not in ['HR', 'ADMIN']:
            queryset = queryset.filter(employee=self.request.user)
        elif employee_id := self.request.GET.get('employee'):
            queryset = queryset.filter(employee_id=employee_id)

        if status := self.request.GET.get('status'):
            queryset = queryset.filter(status=status)

        if leave_type := self.request.GET.get('type'):
            queryset = queryset.filter(leave_type=leave_type)

        return queryset.order_by('-start_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.role in ['HR', 'ADMIN']:
            context['employees'] = CustomUser.objects.filter(role='Employee')
        context['status_choices'] = LeaveRequest.STATUS_CHOICES
        context['leave_types'] = LeaveRequest.LEAVE_TYPE_CHOICES
        return context


class LeaveRequestDetailView(LoginRequiredMixin, RoleRequiredMixin, DetailView):
    model = LeaveRequest
    template_name = 'attendance/leave_detail.html'
    context_object_name = 'leave'
    allowed_roles = ['HR', 'ADMIN', 'EMP']


class LeaveRequestCreateView(LoginRequiredMixin, RoleRequiredMixin, CreateView):
    model = LeaveRequest
    form_class = LeaveRequestForm
    template_name = 'attendance/leave_form.html'
    success_url = reverse_lazy('attendance:leave_list')
    allowed_roles = ['HR', 'ADMIN', 'EMP']

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['employee'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.employee = self.request.user
        messages.success(self.request, "Leave request submitted successfully.")
        return super().form_valid(form)


class LeaveRequestUpdateView(LoginRequiredMixin, RoleRequiredMixin, UpdateView):
    model = LeaveRequest
    form_class = LeaveRequestForm
    template_name = 'attendance/leave_form.html'
    success_url = reverse_lazy('attendance:leave_list')
    allowed_roles = ['HR', 'ADMIN', 'EMP']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role not in ['HR', 'ADMIN']:
            qs = qs.filter(employee=self.request.user)
        return qs

    def form_valid(self, form):
        messages.success(self.request, "Leave request updated successfully.")
        return super().form_valid(form)


class LeaveRequestDeleteView(LoginRequiredMixin, RoleRequiredMixin, DeleteView):
    model = LeaveRequest
    template_name = 'attendance/leave_confirm_delete.html'
    success_url = reverse_lazy('attendance:leave_list')
    allowed_roles = ['HR', 'ADMIN', 'EMP']

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role not in ['HR', 'ADMIN']:
            qs = qs.filter(employee=self.request.user)
        return qs

    def delete(self, request, *args, **kwargs):
        messages.success(request, "Leave request deleted successfully.")
        return super().delete(request, *args, **kwargs)


@login_required
@role_required(['HR', 'ADMIN'])
def approve_leave(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk)

    if leave.status == 'A':
        messages.info(request, "Leave is already approved.")
    else:
        leave.status = 'A'
        leave.approved_by = request.user
        leave.save()
        messages.success(request, "Leave approved successfully.")

    return redirect('attendance:leave_list')


@login_required
@role_required(['HR', 'ADMIN'])
def reject_leave(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk)

    if leave.status == 'R':
        messages.info(request, "Leave is already rejected.")
    else:
        leave.status = 'R'
        leave.approved_by = request.user
        leave.save()
        messages.success(request, "Leave rejected successfully.")

    return redirect('attendance:leave_list')
