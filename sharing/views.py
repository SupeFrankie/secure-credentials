# sharing/views.py
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import CredentialShare
from .serializers import CredentialShareSerializer, ShareCredentialSerializer
from credentials.models import Credential
from accounts.models import User

# REST API Views
class ShareListAPIView(generics.ListAPIView):
    serializer_class = CredentialShareSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        share_type = self.request.query_params.get('type', 'received')
        
        if share_type == 'sent':
            return user.sent_shares.all().order_by('-shared_at')
        else:
            return user.received_shares.all().order_by('-shared_at')

class ShareCredentialAPIView(generics.CreateAPIView):
    serializer_class = ShareCredentialSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, credential_pk):
        try:
            credential = get_object_or_404(Credential, pk=credential_pk)
            
            # only owner can share
            if credential.user != request.user:
                return Response(
                    {"error": "Only the owner can share this credential"},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            serializer = self.get_serializer(
                data=request.data,
                context={'credential': credential, 'request': request}
            )
            
            if serializer.is_valid():
                share = serializer.save()
                return Response(
                    CredentialShareSerializer(share).data,
                    status=status.HTTP_201_CREATED
                )
            
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def accept_share_api(request, pk):
    """Accept a credential share"""
    try:
        share = get_object_or_404(CredentialShare, pk=pk)
        
        # only recipient can accept
        if share.shared_with != request.user:
            return Response(
                {"error": "You can only accept shares meant for you"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if share.status != 'pending':
            return Response(
                {"error": "This share has already been processed"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        share.accept()
        
        # send notification to sharer
        from notifications.tasks import send_acceptance_notification
        send_acceptance_notification.delay(share.id)
        
        return Response(
            CredentialShareSerializer(share).data,
            status=status.HTTP_200_OK
        )
        
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def reject_share_api(request, pk):
    """Reject a credential share"""
    try:
        share = get_object_or_404(CredentialShare, pk=pk)
        
        # only recipient can reject
        if share.shared_with != request.user:
            return Response(
                {"error": "You can only reject shares meant for you"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if share.status != 'pending':
            return Response(
                {"error": "This share has already been processed"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        share.reject()
        
        return Response(
            CredentialShareSerializer(share).data,
            status=status.HTTP_200_OK
        )
        
    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# temp views
@login_required
def share_list_view(request):
    """List pending shares for user"""
    pending_shares = request.user.received_shares.filter(
        status='pending'
    ).select_related('credential', 'shared_by').order_by('-shared_at')
    
    context = {
        'pending_shares': pending_shares,
    }
    return render(request, 'sharing/list.html', context)

@login_required
def share_credential_view(request, credential_pk):
    """Share a credential with another user"""
    credential = get_object_or_404(Credential, pk=credential_pk)
    
    # only owner can share
    if credential.user != request.user:
        messages.error(request, "Only the owner can share this credential")
        return redirect('credential_detail', pk=credential_pk)
    
    if request.method == 'POST':
        try:
            user_email = request.POST.get('user_email')
            permission = request.POST.get('permission')
            message = request.POST.get('message', '')
            
            # find target user
            try:
                target_user = User.objects.get(email=user_email, is_active=True, role='user')
            except User.DoesNotExist:
                messages.error(request, "User not found or inactive")
                return render(request, 'sharing/create.html', {'credential': credential})
            
            # checks if already shared
            if CredentialShare.objects.filter(credential=credential, shared_with=target_user).exists():
                messages.error(request, "Credential already shared with this user")
                return render(request, 'sharing/create.html', {'credential': credential})
            
            # create share
            share = CredentialShare.objects.create(
                credential=credential,
                shared_by=request.user,
                shared_with=target_user,
                permission=permission,
                message=message
            )
            
            # sends notification
            from notifications.tasks import send_share_notification
            send_share_notification.delay(share.id)
            
            messages.success(request, f'Credential shared with {target_user.get_full_name()}!')
            return redirect('credential_detail', pk=credential_pk)
            
        except Exception as e:
            messages.error(request, f'Error sharing credential: {str(e)}')
    
    # get available users to share with
    available_users = User.objects.filter(
        is_active=True, 
        role='user'
    ).exclude(
        id=request.user.id
    ).exclude(
        id__in=credential.shares.values_list('shared_with_id', flat=True)
    )
    
    context = {
        'credential': credential,
        'available_users': available_users,
    }
    return render(request, 'sharing/create.html', context)

@login_required
def share_detail_view(request, pk):
    """View share details and accept/reject"""
    share = get_object_or_404(CredentialShare, pk=pk)
    
    # only recipient can view
    if share.shared_with != request.user:
        messages.error(request, "You can only view shares meant for you")
        return redirect('share_list')
    
    context = {'share': share}
    return render(request, 'sharing/detail.html', context)

@login_required
def accept_share_view(request, pk):
    """Accept a share"""
    share = get_object_or_404(CredentialShare, pk=pk)
    
    if share.shared_with != request.user:
        messages.error(request, "You can only accept shares meant for you")
        return redirect('share_list')
    
    if share.status != 'pending':
        messages.error(request, "This share has already been processed")
        return redirect('share_detail', pk=pk)
    
    if request.method == 'POST':
        share.accept()
        
        # send notification
        from notifications.tasks import send_acceptance_notification
        send_acceptance_notification.delay(share.id)
        
        messages.success(request, 'Share accepted successfully!')
        return redirect('credential_list')
    
    context = {'share': share}
    return render(request, 'sharing/accept_confirm.html', context)

@login_required
def reject_share_view(request, pk):
    """Reject a share"""
    share = get_object_or_404(CredentialShare, pk=pk)
    
    if share.shared_with != request.user:
        messages.error(request, "You can only reject shares meant for you")
        return redirect('share_list')
    
    if share.status != 'pending':
        messages.error(request, "This share has already been processed")
        return redirect('share_detail', pk=pk)
    
    if request.method == 'POST':
        share.reject()
        messages.success(request, 'Share rejected')
        return redirect('share_list')
    
    context = {'share': share}
    return render(request, 'sharing/reject_confirm.html', context)