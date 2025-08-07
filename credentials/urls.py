# goes in file credentials/urls.py
from django.urls import path
from . import views

# API URLs
api_urlpatterns = [
    path('', views.CredentialListCreateAPIView.as_view(), name='api_credential_list'),
    path('<int:pk>/', views.CredentialDetailAPIView.as_view(), name='api_credential_detail'),
    path('<int:pk>/decrypt/', views.decrypt_credential_api, name='api_credential_decrypt'),
]

# template URLs
template_urlpatterns = [
    path('', views.credential_list_view, name='credential_list'),
    path('create/', views.credential_create_view, name='credential_create'),
    path('<int:pk>/', views.credential_detail_view, name='credential_detail'),
    path('<int:pk>/edit/', views.credential_edit_view, name='credential_edit'),
    path('<int:pk>/delete/', views.credential_delete_view, name='credential_delete'),
]

urlpatterns = api_urlpatterns + template_urlpatterns