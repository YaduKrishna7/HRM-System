from django.urls import path
from . import views

app_name = 'payroll'

urlpatterns = [
    path('', views.payroll_list, name='payroll_list'),  # List and search payrolls
    path('create/', views.payroll_create, name='payroll_create'),  # Create payroll record
    path('<int:pk>/', views.payroll_detail, name='payroll_detail'),  # Payroll detail view
    path('<int:pk>/update/', views.payroll_update, name='payroll_update'),  # Update payroll
    path('<int:pk>/delete/', views.payroll_delete, name='payroll_delete'),  # Delete payroll

    path('<int:pk>/payslip_pdf/', views.generate_payslip_pdf, name='generate_payslip_pdf'),  # Generate PDF payslip

    path('report/', views.payroll_report, name='payroll_report'),  # Payroll report view

    path('export/', views.export_payroll, name='export_payroll'),  # Export payroll data as CSV

    path('bulk_mark_paid/', views.bulk_mark_paid, name='bulk_mark_paid'),  # Bulk mark payrolls as paid
    path('bulk_delete/', views.bulk_delete, name='bulk_delete'),  # Bulk delete payroll records
    path('<int:pk>/mark_as_paid/', views.mark_as_paid, name='mark_as_paid'), 

]
