# goes in file sharing/urls.py
from django.urls import path
from . import views

# API URLs
api_urlpatterns = [
    path('', views.ShareListAPIView.as_view(), name='api_share_list'),
    path('credential/<int:credential_pk>/share/', views.ShareCredentialAPIView.as_view(), name='api_share_credential'),
    path('<int:pk>/accept/', views.accept_share_api, name='api_accept_share'),
    path('<int:pk>/reject/', views.reject_share_api, name='api_reject_share'),
]

# template URLs
template_urlpatterns = [
    path('', views.share_list_view, name='share_list'),
    path('credential/<int:credential_pk>/share/', views.share_credential_view, name='share_credential'),
    path('<int:pk>/', views.share_detail_view, name='share_detail'),
    path('<int:pk>/accept/', views.accept_share_view, name='accept_share'),
    path('<int:pk>/reject/', views.reject_share_view, name='reject_share'),
]

urlpatterns = api_urlpatterns + template_urlpatterns