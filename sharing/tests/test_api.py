# for tests/test_api.py
from rest_framework.test import APITestCase
from rest_framework import status
from django.contrib.auth import get_user_model
from django.urls import reverse
from credentials.models import Credential
from sharing.models import CredentialShare

User = get_user_model()

class AuthAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@strathmore.edu',
            password='TestPass123',
            first_name='Test',
            last_name='User'
        )

    def test_login_api(self):
        """Test user login via API"""
        url = reverse('api_login')
        data = {
            'email': 'test@strathmore.edu',
            'password': 'TestPass123'
        }
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertIn('user', response.data)

    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        url = reverse('api_login')
        data = {
            'email': 'test@strathmore.edu',
            'password': 'wrongpassword'
        }
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

class CredentialAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@strathmore.edu',
            password='TestPass123',
            first_name='Test',
            last_name='User'
        )
        self.client.force_authenticate(user=self.user)

    def test_create_credential(self):
        """Test creating credential via API"""
        url = reverse('api_credential_list')
        data = {
            'title': 'Test Credential',
            'description': 'Test description',
            'content': 'Secret content',
            'password': 'TestPass123'
        }
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Credential.objects.count(), 1)

    def test_list_credentials(self):
        """Test listing credentials via API"""
        # Create test credential
        from credentials.services import EncryptionService
        EncryptionService.create_credential(
            user=self.user,
            title='Test Credential',
            description='Test description',
            content='Secret content',
            password='TestPass123'
        )
        
        url = reverse('api_credential_list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_decrypt_credential(self):
        """Test decrypting credential via API"""
        from credentials.services import EncryptionService
        credential = EncryptionService.create_credential(
            user=self.user,
            title='Test Credential',
            description='Test description',
            content='Secret content',
            password='TestPass123'
        )
        
        url = reverse('api_credential_decrypt', kwargs={'pk': credential.pk})
        data = {'password': 'TestPass123'}
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['content'], 'Secret content')

class SharingAPITest(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@strathmore.edu',
            password='TestPass123',
            first_name='User',
            last_name='One'
        )
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@strathmore.edu',
            password='TestPass123',
            first_name='User',
            last_name='Two'
        )
        
        from credentials.services import EncryptionService
        self.credential = EncryptionService.create_credential(
            user=self.user1,
            title='Test Credential',
            description='Test description',
            content='Secret content',
            password='TestPass123'
        )

    def test_share_credential(self):
        """Test sharing credential via API"""
        self.client.force_authenticate(user=self.user1)
        
        url = reverse('api_share_credential', kwargs={'credential_pk': self.credential.pk})
        data = {
            'user_email': 'user2@strathmore.edu',
            'permission': 'read',
            'message': 'Please check this credential'
        }
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CredentialShare.objects.count(), 1)

    def test_accept_share(self):
        """Test accepting share via API"""
        # Create share
        share = CredentialShare.objects.create(
            credential=self.credential,
            shared_by=self.user1,
            shared_with=self.user2,
            permission='read'
        )
        
        self.client.force_authenticate(user=self.user2)
        
        url = reverse('api_accept_share', kwargs={'pk': share.pk})
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        share.refresh_from_db()
        self.assertEqual(share.status, 'accepted')
