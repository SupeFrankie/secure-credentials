# for services.py
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from .models import Credential
from accounts.models import User, UserEncryptionKey

class EncryptionService:
    """Service for handling encryption/decryption operations"""

    @staticmethod
    def verify_user_password(user, password):
        """Verify user password for decryption authorization"""
        authenticated_user = authenticate(username=user.email, password=password)
        return authenticated_user is not None

    @staticmethod
    def get_user_encryption_key(user, password):
        """Get user's decryption key after password verification"""
        if not EncryptionService.verify_user_password(user, password):
            raise ValidationError("Invalid password")
        
        try:
            encryption_key = user.encryption_key
            return encryption_key.get_decrypted_key()
        except UserEncryptionKey.DoesNotExist:
            raise ValidationError("User encryption key not found")

    @staticmethod
    def create_credential(user, title, description, content, password):
        """Create an encrypted credential"""
        user_key = EncryptionService.get_user_encryption_key(user, password)
        
        credential = Credential(
            user=user,
            title=title,
            description=description
        )
        
        credential.encrypt_content(content, user_key)
        credential.save()
        
        return credential

    @staticmethod
    def decrypt_credential(credential, user, password):
        """Decrypt credential content"""
        # for shared credentials, use the original owner's key
        key_owner = credential.user if credential.user == user else credential.user
        user_key = EncryptionService.get_user_encryption_key(key_owner, password)
        
        return credential.decrypt_content(user_key)

    @staticmethod
    def update_credential_content(credential, content, user, password):
        """Update credential content with new encryption"""
        user_key = EncryptionService.get_user_encryption_key(user, password)
        credential.encrypt_content(content, user_key)
        credential.save()
        
        return credential