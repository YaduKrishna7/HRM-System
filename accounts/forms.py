from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.validators import RegexValidator
from .models import CustomUser


class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    phone = forms.CharField(
        max_length=15,
        validators=[RegexValidator(r'^\d+$', 'Only numeric digits allowed.')]
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'phone', 'password1', 'password2', 'role']
        widgets = {
            'role': forms.Select(attrs={'class': 'form-control'})
        }


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'first_name', 'last_name', 'phone', 'profile_pic']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Optional: hide the role field if not superuser
        if not self.instance.is_superuser:
            self.fields.pop('role', None)
