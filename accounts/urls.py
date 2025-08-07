# goes in file accounts/urls.py
from django.urls import path
from . import views

# API URLs
api_urlpatterns = [
    path('login/', views.LoginAPIView.as_view(), name='api_login'),
    path('logout/', views.LogoutAPIView.as_view(), name='api_logout'),
    path('users/', views.UserListCreateAPIView.as_view(), name='api_user_list'),
    path('users/<int:pk>/', views.UserDetailAPIView.as_view(), name='api_user_detail'),
]

# Template URLs
template_urlpatterns = [
    path('', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('admin/dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
]

urlpatterns = api_urlpatterns + template_urlpatterns