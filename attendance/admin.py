from django.contrib import admin
from django.contrib.auth.models import Group
from .models import Attendance, LeaveRequest
from .forms import AttendanceBulkForm
from django.urls import path
from django.shortcuts import render
from django.http import HttpResponseRedirect

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('employee', 'date', 'check_in', 'check_out', 'status', 'hours_worked')
    list_filter = ('status', 'date')
    search_fields = ('employee__username', 'employee__first_name')
    readonly_fields = ('ip_address', 'created_at', 'updated_at')
    actions = ['export_as_csv']

    def export_as_csv(self, request, queryset):
        # Implement CSV export logic
        pass


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('employee', 'leave_type', 'start_date', 'end_date', 'duration', 'status')
    list_filter = ('leave_type', 'status', 'start_date')
    search_fields = ('employee__username', 'employee__first_name')
    readonly_fields = ('created_at', 'updated_at')
    actions = ['approve_selected', 'reject_selected']

    def approve_selected(self, request, queryset):
        queryset.update(status='A', approved_by=request.user)
    approve_selected.short_description = "Approve selected leaves"

    def reject_selected(self, request, queryset):
        queryset.update(status='R', approved_by=request.user)
    reject_selected.short_description = "Reject selected leaves"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('bulk-approve/', self.admin_site.admin_view(self.bulk_approve), name='bulk_approve'),
        ]
        return custom_urls + urls

    def bulk_approve(self, request):
        if request.method == 'POST':
            # Handle bulk approval logic
            return HttpResponseRedirect("../")
        
        return render(request, 'admin/bulk_approve.html')