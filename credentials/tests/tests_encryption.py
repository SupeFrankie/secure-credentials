# for tests/test_encryption.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from credentials.services import EncryptionService
from credentials.models import Credential
import secrets

User = get_user_model()

class EncryptionServiceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@strathmore.edu',
            password='TestPass123',
            first_name='Test',
            last_name='User'
        )

    def test_user_encryption_key_creation(self):
        """Test that encryption key is created when user is created"""
        self.assertTrue(hasattr(self.user, 'encryption_key'))
        self.assertIsNotNone(self.user.encryption_key.encrypted_key)
        self.assertIsNotNone(self.user.encryption_key.key_hash)

    def test_password_verification(self):
        """Test password verification"""
        self.assertTrue(EncryptionService.verify_user_password(self.user, 'TestPass123'))
        self.assertFalse(EncryptionService.verify_user_password(self.user, 'wrongpassword'))

    def test_encryption_decryption_flow(self):
        """Test complete encryption/decryption flow"""
        # Create credential
        credential = EncryptionService.create_credential(
            user=self.user,
            title='Test Credential',
            description='Test description',
            content='Secret content here',
            password='TestPass123'
        )
        
        # Verify credential was created
        self.assertEqual(credential.title, 'Test Credential')
        self.assertEqual(credential.user, self.user)
        self.assertIsNotNone(credential.encrypted_content)
        
        # Decrypt content
        decrypted_content = EncryptionService.decrypt_credential(
            credential, self.user, 'TestPass123'
        )
        
        self.assertEqual(decrypted_content, 'Secret content here')

    def test_invalid_password_decryption(self):
        """Test that invalid password fails decryption"""
        credential = EncryptionService.create_credential(
            user=self.user,
            title='Test Credential',
            description='Test description',
            content='Secret content',
            password='TestPass123'
        )
        
        with self.assertRaises(Exception):
            EncryptionService.decrypt_credential(
                credential, self.user, 'wrongpassword'
            )
