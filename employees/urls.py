from django.urls import path
from .views import (
    DepartmentListView, DepartmentCreateView, DepartmentUpdateView, DepartmentDeleteView,
    EmployeeListView, EmployeeCreateView, EmployeeUpdateView, EmployeeDeleteView, EmployeeDetailView,
    EmployeeDocumentCreateView, EmployeeDocumentDeleteView, export_employees, EmployeeSelfServiceView
)

app_name = 'employees'

urlpatterns = [
    # Department URLs
    path('departments/', DepartmentListView.as_view(), name='department_list'),
    path('departments/add/', DepartmentCreateView.as_view(), name='department_create'),
    path('departments/<int:pk>/edit/', DepartmentUpdateView.as_view(), name='department_update'),
    path('departments/<int:pk>/delete/', DepartmentDeleteView.as_view(), name='department_delete'),
    
    # Employee URLs
    path('', EmployeeListView.as_view(), name='employee_list'),
    path('add/', EmployeeCreateView.as_view(), name='employee_create'),
    path('<int:pk>/', EmployeeDetailView.as_view(), name='employee_detail'),
    path('<int:pk>/edit/', EmployeeUpdateView.as_view(), name='employee_update'),
    path('<int:pk>/delete/', EmployeeDeleteView.as_view(), name='employee_delete'),
    path('export/', export_employees, name='employee_export'),
    
    # Document URLs
    path('<int:employee_id>/documents/add/', EmployeeDocumentCreateView.as_view(), name='document_create'),
    path('documents/<int:pk>/delete/', EmployeeDocumentDeleteView.as_view(), name='document_delete'),
    path('self-service/', EmployeeSelfServiceView.as_view(), name='self_service'),
]