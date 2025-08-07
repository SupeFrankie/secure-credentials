from django.db import models
from django.conf import settings
from django.utils import timezone

class CredentialShare(models.Model):
    PERMISSION_CHOICES = [
        ('read', 'Read Only'),
        ('write', 'Read & Write'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]

    credential = models.ForeignKey('credentials.Credential', on_delete=models.CASCADE, related_name='shares')
    shared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_shares')
    shared_with = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='received_shares')
    permission = models.CharField(max_length=10, choices=PERMISSION_CHOICES, default='read')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    shared_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    message = models.TextField(blank=True, null=True)  # optional message from sharer

    class Meta:
        unique_together = ['credential', 'shared_with']
        ordering = ['-shared_at']

    def __str__(self):
        return f"{self.credential.title} shared with {self.shared_with.get_full_name()}"

    def accept(self):
        """Accept the share"""
        self.status = 'accepted'
        self.accepted_at = timezone.now()
        self.save()

    def reject(self):
        """Reject the share"""
        self.status = 'rejected'
        self.save()

    @property
    def is_pending(self):
        return self.status == 'pending'

    @property
    def is_accepted(self):
        return self.status == 'accepted'