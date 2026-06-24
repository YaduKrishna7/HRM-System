from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import Employee, EmployeeHistory

User = get_user_model()


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Automatically create an Employee profile when a new User is created.
    """
    if created:
        print(f"[Signal] User created: {instance} (id: {instance.id})")
        try:
            employee, created_emp = Employee.objects.get_or_create(
                user=instance,
                defaults={
                    'created_by': instance,
                    'position': 'Not Assigned'  # Required placeholder
                }
            )
            if created_emp:
                print(f"[Signal] Employee profile created for user {instance}")
            else:
                print(f"[Signal] Employee profile already exists for user {instance}")
        except Exception as e:
            print(f"[Signal ERROR] Failed to create employee profile for user {instance}: {e}")


@receiver(pre_save, sender=Employee)
def log_employee_changes(sender, instance, **kwargs):
    """
    Track changes to Employee fields and log them in EmployeeHistory.
    """
    if instance.pk:
        try:
            old = Employee.objects.get(pk=instance.pk)
        except Employee.DoesNotExist:
            return  # No history to compare if employee doesn't exist yet

        for field in instance._meta.fields:
            if field.name in ['created_at', 'updated_at']:
                continue  # Skip auto-managed fields

            old_val = getattr(old, field.name)
            new_val = getattr(instance, field.name)

            if old_val != new_val:
                EmployeeHistory.objects.create(
                    employee=instance,
                    action='UPDATE',
                    changed_by=getattr(instance, 'updated_by', None),  # Set this in view/form
                    changed_field=field.name,
                    old_value=str(old_val) if old_val is not None else '',
                    new_value=str(new_val) if new_val is not None else ''
                )
