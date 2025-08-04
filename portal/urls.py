from django.urls import path
from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('home/', views.HomeView.as_view(), name='home'),
    path('add-student/', views.AddStudentView.as_view(), name='add_student'),
    path('edit-student/<int:pk>/', views.EditStudentView.as_view(), name='edit_student'),
    path('delete-student/<int:pk>/', views.DeleteStudentView.as_view(), name='delete_student'),
] 