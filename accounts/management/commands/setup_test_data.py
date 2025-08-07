# management/commands/setup_test_data.py
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from credentials.services import EncryptionService

User = get_user_model()

class Command(BaseCommand):
    help = 'Create test users and sample data'

    def handle(self, *args, **options):
        # Create test users
        test_users = [
            {
                'username': 'john',
                'email': 'john@strathmore.edu',
                'password': 'J0hnny@test14',
                'first_name': 'John',
                'last_name': 'Wamalwa',
                'role': 'user'
            },
            {
                'username': 'jane',
                'email': 'jane@strathmore.edu',
                'password': 'Jayn3@secur11',
                'first_name': 'Jane',
                'last_name': 'Kioko',
                'role': 'user'
            },
            {
                'username': 'alice',
                'email': 'alice@strathmore.edu',
                'password': 'al1c1a@k3yzz',
                'first_name': 'Alice',
                'last_name': 'Kariuki',
                'role': 'user'
            }
        ]

        for user_data in test_users:
            if not User.objects.filter(email=user_data['email']).exists():
                user = User.objects.create_user(**user_data)
                self.stdout.write(
                    self.style.SUCCESS(f'Created user: {user.email}')
                )

        # Create sample credentials
        john = User.objects.get(email='john@strathmore.edu')
        
        sample_credentials = [
            {
                'title': 'Production Database',
                'description': 'Main production database credentials',
                'content': 'Host: prod.db.strathmore.edu\nUsername: prod_user\nPassword: T3am_K3nya0_2025\nPort: 5432'
            },
            {
                'title': 'AWS Root Account',
                'description': 'AWS root account access keys',
                'content': 'Access Key: AKIAIOSFODNN7EXAMPLE\nSecret Key: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\nRegion: us-east-1'
            }
        ]

        for cred_data in sample_credentials:
            try:
                EncryptionService.create_credential(
                    user=john,
                    title=cred_data['title'],
                    description=cred_data['description'],
                    content=cred_data['content'],
                    password='Password123'
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created credential: {cred_data["title"]}')
                )
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Failed to create credential: {str(e)}')
                )

        self.stdout.write(
            self.style.SUCCESS('Test data setup completed!')
        )