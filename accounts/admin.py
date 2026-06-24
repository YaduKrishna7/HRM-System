from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser

class CustomUserAdmin(UserAdmin):
    model = CustomUser

    # Admin listing page
    list_display = ('username', 'email', 'phone', 'role', 'is_active')
    list_filter = ('role', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email', 'phone')
    ordering = ('-date_joined',)

    # For viewing/updating existing user
    fieldsets = UserAdmin.fieldsets + (
        ('HRMS Info', {
            'fields': (
                'role',
                'phone',
                'profile_pic',
                'termination_date',
                'sick_leave_balance',
                'vacation_leave_balance',
            )
        }),
    )

    # For adding a new user
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('HRMS Info', {
            'fields': (
                'role',
                'phone',
                'profile_pic',
            )
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        # Restrict non-superusers from editing sensitive fields
        if not request.user.is_superuser:
            return self.readonly_fields + ('termination_date', 'role')
        return super().get_readonly_fields(request, obj)

admin.site.register(CustomUser, CustomUserAdmin)


# in admin.py
admin.site.site_header = "HR Management System Admin"
admin.site.site_title = "HRMS Admin Portal"
admin.site.index_title = "Welcome to the HRMS Dashboard"