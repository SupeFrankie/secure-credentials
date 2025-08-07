# credentials/views.py
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Credential
from .serializers import (
    CredentialSerializer, CredentialCreateSerializer, 
    CredentialUpdateSerializer, CredentialDecryptSerializer
)
from .services import EncryptionService

# REST API Views
class CredentialListCreateAPIView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CredentialCreateSerializer
        return CredentialSerializer

    def get_queryset(self):
        user = self.request.user
        # return user own credentials and shared credentials
        own_credentials = Credential.objects.filter(user=user)
        shared_credentials = Credential.objects.filter(
            shares__shared_with=user,
            shares__status='accepted'
        )
        return own_credentials.union(shared_credentials).order_by('-created_at')

class CredentialDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return CredentialUpdateSerializer
        return CredentialSerializer

    def get_queryset(self):
        user = self.request.user
        # user can access their own credentials or shared credentials
        return Credential.objects.filter(
            Q(user=user) | 
            Q(shares__shared_with=user, shares__status='accepted')
        ).distinct()

    def perform_destroy(self, instance):
        # only owner can delete
        if instance.user != self.request.user:
            raise permissions.PermissionDenied("Only the owner can delete this credential")
        instance.delete()

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def decrypt_credential_api(request, pk):
    """API endpoint to decrypt credential content"""
    try:
        credential = get_object_or_404(Credential, pk=pk)
        
        # checks access permission
        user = request.user
        has_access = (
            credential.user == user or
            credential.shares.filter(shared_with=user, status='accepted').exists()
        )
        
        if not has_access:
            return Response(
                {"error": "You don't have access to this credential"}, 
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = CredentialDecryptSerializer(
            data=request.data, 
            context={'credential': credential, 'request': request}
        )
        
        if serializer.is_valid():
            return Response({
                'content': serializer.validated_data['decrypted_content']
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
    except Exception as e:
        return Response(
            {"error": str(e)}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# template views
@login_required
def credential_list_view(request):
    """Display user's credentials and shared credentials"""
    user = request.user
    
    # get user's own credentials
    own_credentials = user.credentials.all().order_by('-created_at')
    
    # get shared credentials
    shared_credentials = Credential.objects.filter(
        shares__shared_with=user,
        shares__status='accepted'
    ).select_related('user').prefetch_related('shares').order_by('-created_at')
    
    context = {
        'own_credentials': own_credentials,
        'shared_credentials': shared_credentials,
    }
    return render(request, 'credentials/list.html', context)

@login_required
def credential_create_view(request):
    """Create new credential"""
    if request.method == 'POST':
        try:
            title = request.POST.get('title')
            description = request.POST.get('description', '')
            content = request.POST.get('content')
            password = request.POST.get('password')
            
            credential = EncryptionService.create_credential(
                user=request.user,
                title=title,
                description=description,
                content=content,
                password=password
            )
            
            messages.success(request, 'Credential created successfully!')
            return redirect('credential_detail', pk=credential.pk)
            
        except Exception as e:
            messages.error(request, f'Error creating credential: {str(e)}')
    
    return render(request, 'credentials/create.html')

@login_required
def credential_detail_view(request, pk):
    """View credential details"""
    credential = get_object_or_404(Credential, pk=pk)
    
    # checks access permission
    user = request.user
    has_access = (
        credential.user == user or
        credential.shares.filter(shared_with=user, status='accepted').exists()
    )
    
    if not has_access:
        messages.error(request, "You don't have access to this credential")
        return redirect('credential_list')
    
    # checks permissions
    can_edit = credential.user == user or credential.shares.filter(
        shared_with=user, status='accepted', permission='write'
    ).exists()
    
    can_share = credential.user == user
    can_delete = credential.user == user
    
    context = {
        'credential': credential,
        'can_edit': can_edit,
        'can_share': can_share,
        'can_delete': can_delete,
        'shares': credential.shares.select_related('shared_with', 'shared_by').all()
    }
    return render(request, 'credentials/detail.html', context)

@login_required
def credential_edit_view(request, pk):
    """Edit credential"""
    credential = get_object_or_404(Credential, pk=pk)
    
    # check edit permission
    user = request.user
    can_edit = (
        credential.user == user or
        credential.shares.filter(shared_with=user, status='accepted', permission='write').exists()
    )
    
    if not can_edit:
        messages.error(request, "You don't have permission to edit this credential")
        return redirect('credential_detail', pk=pk)
    
    if request.method == 'POST':
        try:
            credential.title = request.POST.get('title', credential.title)
            credential.description = request.POST.get('description', credential.description)
            
            # update content if provided
            new_content = request.POST.get('content')
            password = request.POST.get('password')
            
            if new_content and password:
                EncryptionService.update_credential_content(
                    credential=credential,
                    content=new_content,
                    user=user,
                    password=password
                )
            else:
                credential.save()
            
            messages.success(request, 'Credential updated successfully!')
            return redirect('credential_detail', pk=pk)
            
        except Exception as e:
            messages.error(request, f'Error updating credential: {str(e)}')
    
    context = {'credential': credential}
    return render(request, 'credentials/edit.html', context)

@login_required
def credential_delete_view(request, pk):
    """Delete credential"""
    credential = get_object_or_404(Credential, pk=pk)
    
    # only owner can delete
    if credential.user != request.user:
        messages.error(request, "Only the owner can delete this credential")
        return redirect('credential_detail', pk=pk)
    
    if request.method == 'POST':
        credential.delete()
        messages.success(request, 'Credential deleted successfully!')
        return redirect('credential_list')
    
    context = {'credential': credential}
    return render(request, 'credentials/delete_confirm.html', context)