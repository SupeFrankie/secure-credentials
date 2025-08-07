from django.db import models
from django.conf import settings
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import base64
import os

class Credential(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='credentials')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    encrypted_content = models.TextField()  # AES encrypted sensitive data
    encryption_method = models.CharField(max_length=50, default='AES-256-CBC')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.user.get_full_name()}"

    def encrypt_content(self, content, user_key):
        """Encrypt content using AES-256-CBC with user's key"""
        # generate random IV
        iv = os.urandom(16)
        
        # create cipher
        cipher = Cipher(
            algorithms.AES(user_key),
            modes.CBC(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        # content to match block size
        content_bytes = content.encode('utf-8')
        padding_length = 16 - (len(content_bytes) % 16)
        padded_content = content_bytes + bytes([padding_length] * padding_length)
        
        # encrypt
        encrypted_data = encryptor.update(padded_content) + encryptor.finalize()
        
        # combine IV and encrypted data, then base64 encode
        combined = iv + encrypted_data
        self.encrypted_content = base64.b64encode(combined).decode('utf-8')

    def decrypt_content(self, user_key):
        """Decrypt content using user's key"""
        try:
            # decode base64
            combined = base64.b64decode(self.encrypted_content.encode('utf-8'))
            
            # extract IV and encrypted data
            iv = combined[:16]
            encrypted_data = combined[16:]
            
            # create cipher
            cipher = Cipher(
                algorithms.AES(user_key),
                modes.CBC(iv),
                backend=default_backend()
            )
            decryptor = cipher.decryptor()
            
            # decrypt
            padded_content = decryptor.update(encrypted_data) + decryptor.finalize()
            
            # remove padding
            padding_length = padded_content[-1]
            content = padded_content[:-padding_length]
            
            return content.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Failed to decrypt content: {str(e)}")