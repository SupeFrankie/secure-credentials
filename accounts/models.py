from django.contrib.auth.models import AbstractUser
from django.db import models
from cryptography.fernet import Fernet
import secrets
import hashlib

class CredentialShare(models.Model):
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE)
    credential = models.TextField()
    shared_with = models.EmailField()
    shared_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} shared credential"


class User(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('user', 'Regular User'),
    ]
    
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'first_name', 'last_name']
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.email})"
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    def save(self, *args, **kwargs):
        #encryption key for the  created user
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new:
            UserEncryptionKey.objects.create(user=self)
            
class UserEncryptionKey(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='encryption_key')
    encrypted_key = models.TextField()  # fernet encrypted user key
    key_hash = models.CharField(max_length=64)  # SHA-256 hash for verification
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.encrypted_key:
            # 32-byte random key
            user_key = secrets.token_bytes(32)
        
            # encrypt the user key with system key
            from django.conf import settings
            fernet = Fernet(settings.ENCRYPTION_KEY)
            self.encrypted_key = fernet.encrypt(user_key).decode()
        
            # store hash for verification
            self.key_hash = hashlib.sha256(user_key).hexdigest()
        super().save(*args, **kwargs)

    def get_decrypted_key(self):
        """Decrypt and return the user's encryption key"""
        from django.conf import settings
        fernet = Fernet(settings.ENCRYPTION_KEY)
        return fernet.decrypt(self.encrypted_key.encode())

    def __str__(self):
        return f"Encryption key for {self.user.email}"
            
