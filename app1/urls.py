from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('register/check_field/', views.check_register_field, name='check_register_field'),
    path('register/check_password/', views.check_password, name='check_password'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_user, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('add_expense/', views.add_expense, name='add_expense'),
    path('expense_history/', views.expense_history, name='expense_history'),
    path('edit_expense/<int:expense_id>/', views.edit_expense, name='edit_expense'),
    path('delete_expense/<int:expense_id>/', views.delete_expense, name='delete_expense'),
]
