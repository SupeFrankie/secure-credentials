# for notifications/tasks.py

from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.urls import reverse
from sharing.models import CredentialShare

@shared_task
def send_share_notification(share_id):
    """Send email notification when credential is shared"""
    try:
        share = CredentialShare.objects.select_related(
            'credential', 'shared_by', 'shared_with'
        ).get(id=share_id)
        
        subject = f'New Credential Shared: {share.credential.title}'
        
        # create share acceptance URL
        share_url = f"{settings.SITE_URL}{reverse('share_detail', kwargs={'pk': share.id})}"
        
        context = {
            'share': share,
            'credential': share.credential,
            'shared_by': share.shared_by,
            'shared_with': share.shared_with,
            'share_url': share_url,
        }
        
        # render email templates
        html_message = render_to_string('emails/share_notification.html', context)
        plain_message = render_to_string('emails/share_notification.txt', context)
        
        send_mail(
            subject=subject,
            message=plain_message,
            html_message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[share.shared_with.email],
            fail_silently=False,
        )
        
        return f"Share notification sent to {share.shared_with.email}"
        
    except Exception as e:
        return f"Failed to send share notification: {str(e)}"

@shared_task
def send_acceptance_notification(share_id):
    """Send email notification when share is accepted"""
    try:
        share = CredentialShare.objects.select_related(
            'credential', 'shared_by', 'shared_with'
        ).get(id=share_id)
        
        subject = f'Credential Share Accepted: {share.credential.title}'
        
        context = {
            'share': share,
            'credential': share.credential,
            'shared_by': share.shared_by,
            'shared_with': share.shared_with,
        }
        
        # render email templates
        html_message = render_to_string('emails/acceptance_notification.html', context)
        plain_message = render_to_string('emails/acceptance_notification.txt', context)
        
        send_mail(
            subject=subject,
            message=plain_message,
            html_message=html_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[share.shared_by.email],
            fail_silently=False,
        )
        
        return f"Acceptance notification sent to {share.shared_by.email}"
        
    except Exception as e:
        return f"Failed to send acceptance notification: {str(e)}"