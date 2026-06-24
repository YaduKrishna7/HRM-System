from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from .models import LeaveRequest
from django.utils.html import strip_tags
from datetime import timedelta


@receiver(post_save, sender=LeaveRequest)
def handle_leave_status_change(sender, instance, created, **kwargs):
    if not created and instance.tracker.has_changed('status'):
        # Send status change email
        subject = f"Leave Request {instance.get_status_display()}"
        html_message = render_to_string('emails/leave_status_change.html', {
            'leave': instance,
            'approver': instance.approved_by.get_full_name() if instance.approved_by else 'System'
        })
        
        send_mail(
            subject,
            strip_tags(html_message),
            settings.DEFAULT_FROM_EMAIL,
            [instance.employee.email],
            html_message=html_message,
            fail_silently=True
        )
        
        # If approved, mark attendance as On Leave
        if instance.status == 'A':
            from django.utils.dateparse import parse_date
            from .models import Attendance
            
            current_date = instance.start_date
            while current_date <= instance.end_date:
                Attendance.objects.update_or_create(
                    employee=instance.employee,
                    date=current_date,
                    defaults={
                        'status': 'O',
                        'notes': f'On {instance.get_leave_type_display()}'
                    }
                )
                current_date += timedelta(days=1)