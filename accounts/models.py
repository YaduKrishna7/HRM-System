from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('HR', 'HR Manager'),
        ('EMP', 'Employee'),
        ('ADMIN', 'System Admin'),
    )
    
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='EMP')
    phone = models.CharField(
        max_length=15, 
        blank=True, 
        validators=[RegexValidator(r'^\d+$', 'Phone number must contain only digits.')]
    )
    profile_pic = models.ImageField(upload_to='profile_pics/', blank=True, null=True)
    termination_date = models.DateField(null=True, blank=True)
    
    sick_leave_balance = models.PositiveIntegerField(default=0)
    vacation_leave_balance = models.PositiveIntegerField(default=0)
    
    def clean(self):
        # role is already validated by choices, this is optional
        if self.role not in dict(self.ROLE_CHOICES):
            raise ValidationError("Invalid role selected.")

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
