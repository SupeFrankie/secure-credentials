# management/commands/create_admin.py
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from accounts.models import UserEncryptionKey

User = get_user_model()

class Command(BaseCommand):
    help = 'Create admin user with encryption key'

    def add_arguments(self, parser):
        parser.add_argument('--email', type=str, help='Admin email')
        parser.add_argument('--password', type=str, help='Admin password')
        parser.add_argument('--name', type=str, help='Admin full name')

    def handle(self, *args, **options):
        email = options['email'] or 'admin@strathmore.edu'
        password = options['password'] or 'Admin@123'
        name = options['name'] or 'System Administrator'
        
        if User.objects.filter(email=email).exists():
            self.stdout.write(
                self.style.WARNING(f'User with email {email} already exists')
            )
            return
        
        # Split name
        name_parts = name.split(' ', 1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ''
        
        # Create admin user
        admin_user = User.objects.create_user(
            username=email.split('@')[0],
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role='admin',
            is_staff=True,
            is_superuser=True
        )
        
        self.stdout.write(
            self.style.SUCCESS(f'Admin user created successfully: {email}')
        )
        self.stdout.write(f'Password: {password}')