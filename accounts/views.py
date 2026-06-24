from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import UserRegisterForm, UserUpdateForm
from attendance.models import LeaveRequest
from employees.models import Employee  # optional if you’re not using it directly


def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request,'accounts/home.html')

def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Registration failed. Please correct the errors below.')
    else:
        form = UserRegisterForm()
    return render(request, 'accounts/register.html', {'form': form})

@login_required
def profile(request):
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            # Optionally protect 'role' if it's accidentally included
            if 'role' in form.cleaned_data and not request.user.is_superuser:
                del form.cleaned_data['role']
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserUpdateForm(instance=request.user)
    return render(request, 'accounts/profile.html', {'form': form})

@login_required
def dashboard(request):
    recent_leaves = LeaveRequest.objects.filter(employee=request.user).order_by('-created_at')[:5]

    # Optional: get employee profile if you have a separate Employee model
    employee_profile = getattr(request.user, 'employee_profile', None)

    context = {
        'recent_leaves': recent_leaves,
        'employee_profile': employee_profile,  # optional
        'user_role': request.user.get_role_display()
    }
    return render(request, 'accounts/dashboard.html', context)
