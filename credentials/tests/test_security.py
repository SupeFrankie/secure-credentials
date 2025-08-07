# for tests/test_security.py
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from credentials.models import Credential
from sharing.models import CredentialShare

User = get_user_model()

class SecurityTest(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@strathmore.edu',
            password='TestPass123'
        )
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@strathmore.edu',
            password='TestPass123'
        )
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@strathmore.edu',
            password='AdminPass123',
            role='admin',
            is_staff=True
        )

    def test_unauthorized_access_protection(self):
        """Test that unauthorized users cannot access credentials"""
        from credentials.services import EncryptionService
        credential = EncryptionService.create_credential(
            user=self.user1,
            title='Secret Credential',
            description='Private credential',
            content='Top secret content',
            password='TestPass123'
        )
        
        client = Client()
        
        # Test unauthenticated access
        response = client.get(reverse('credential_detail', kwargs={'pk': credential.pk}))
        self.assertEqual(response.status_code, 302)  # Redirect to login
        
        # Test authenticated but unauthorized access
        client.login(email='user2@strathmore.edu', password='TestPass123')
        response = client.get(reverse('credential_detail', kwargs={'pk': credential.pk}))
        self.assertEqual(response.status_code, 302)  # Redirect with error

    def test_admin_cannot_decrypt_content(self):
        """Test that admin cannot decrypt user content"""
        from credentials.services import EncryptionService
        credential = EncryptionService.create_credential(
            user=self.user1,
            title='User Credential',
            description='User private credential',
            content='User secret content',
            password='TestPass123'
        )
        
        # Admin should be able to see credential metadata but not decrypt
        api_client = APIClient()
        api_client.force_authenticate(user=self.admin_user)
        
        # Admin can view credential details (metadata only)
        response = api_client.get(reverse('api_credential_detail', kwargs={'pk': credential.pk}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # But admin cannot decrypt with user's password
        decrypt_url = reverse('api_credential_decrypt', kwargs={'pk': credential.pk})
        response = api_client.post(decrypt_url, {'password': 'TestPass123'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_share_permission_enforcement(self):
        """Test that share permissions are properly enforced"""
        from credentials.services import EncryptionService
        credential = EncryptionService.create_credential(
            user=self.user1,
            title='Shared Credential',
            description='Credential to be shared',
            content='Shared content',
            password='TestPass123'
        )
        
        # Create read-only share
        share = CredentialShare.objects.create(
            credential=credential,
            shared_by=self.user1,
            shared_with=self.user2,
            permission='read',
            status='accepted'
        )
        
        api_client = APIClient()
        api_client.force_authenticate(user=self.user2)
        
        # User2 should be able to view and decrypt
        response = api_client.get(reverse('api_credential_detail', kwargs={'pk': credential.pk}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # But user2 should not be able to delete (only owner can)
        response = api_client.delete(reverse('api_credential_detail', kwargs={'pk': credential.pk}))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_encryption_key_isolation(self):
        """Test that user encryption keys are properly isolated"""
        # Each user should have their own encryption key
        self.assertNotEqual(
            self.user1.encryption_key.encrypted_key,
            self.user2.encryption_key.encrypted_key
        )
        
        # Keys should be different even after refresh
        self.user1.encryption_key.refresh_from_db()
        self.user2.encryption_key.refresh_from_db()
        
        self.assertNotEqual(
            self.user1.encryption_key.get_decrypted_key(),
            self.user2.encryption_key.get_decrypted_key()
        )

    def test_password_required_for_decryption(self):
        """Test that password is always required for decryption"""
        from credentials.services import EncryptionService
        credential = EncryptionService.create_credential(
            user=self.user1,
            title='Protected Credential',
            description='Password protected',
            content='Protected content',
            password='TestPass123'
        )
        
        api_client = APIClient()
        api_client.force_authenticate(user=self.user1)
        
        # Decryption without password should fail
        decrypt_url = reverse('api_credential_decrypt', kwargs={'pk': credential.pk})
        response = api_client.post(decrypt_url, {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Decryption with wrong password should fail
        response = api_client.post(decrypt_url, {'password': 'wrongpassword'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # Decryption with correct password should succeed
        response = api_client.post(decrypt_url, {'password': 'TestPass123'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
