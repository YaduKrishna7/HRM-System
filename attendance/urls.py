from django.urls import path
from . import views

app_name = 'attendance'

urlpatterns = [
    # Attendance
    path('', views.AttendanceListView.as_view(), name='list'),
    path('mark/', views.mark_attendance, name='mark'),
    path('<int:pk>/', views.AttendanceDetailView.as_view(), name='detail'),
    path('<int:pk>/update/', views.AttendanceUpdateView.as_view(), name='update'),  # Added
    path('bulk/', views.bulk_mark_attendance, name='bulk_mark'),
    path('api/checkinout/', views.check_in_out, name='check_in_out'),

    # Leave Requests
    path('leaves/', views.LeaveRequestListView.as_view(), name='leave_list'),
    path('leaves/add/', views.LeaveRequestCreateView.as_view(), name='leave_create'),
    path('leaves/<int:pk>/', views.LeaveRequestDetailView.as_view(), name='leave_detail'),
    path('leaves/<int:pk>/approve/', views.approve_leave, name='leave_approve'),
    path('leaves/<int:pk>/reject/', views.reject_leave, name='leave_reject'),
    path('leaves/<int:pk>/edit/', views.LeaveRequestUpdateView.as_view(), name='leave_update'),
    path('leaves/<int:pk>/delete/', views.LeaveRequestDeleteView.as_view(), name='leave_delete'),
]