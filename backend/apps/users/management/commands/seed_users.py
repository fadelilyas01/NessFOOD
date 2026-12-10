
import os
import secrets
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import IntegrityError

User = get_user_model()


class Command(BaseCommand):
    help = 'Seeds the database with development users using environment variables (DEBUG only)'

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('seed_users is disabled when DEBUG is False.')

        users_to_create = [
            {
                'email': 'admin@nessfood.com',
                'env_var': 'SEED_ADMIN_PASSWORD',
                'role': 'admin',
                'first_name': 'Admin',
                'last_name': 'System',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'email': 'manager@nessfood.com',
                'env_var': 'SEED_MANAGER_PASSWORD',
                'role': 'admin',
                'first_name': 'Jane',
                'last_name': 'Manager',
                'is_staff': True,
                'is_superuser': False,
            },
            {
                'email': 'user@nessfood.com',
                'env_var': 'SEED_USER_PASSWORD',
                'role': 'client',
                'first_name': 'John',
                'last_name': 'Doe',
                'is_staff': False,
                'is_superuser': False,
            },
        ]

        for user_data in users_to_create:
            email = user_data['email']
            password = os.getenv(user_data['env_var']) or secrets.token_urlsafe(16)
            try:
                if not User.objects.filter(email=email).exists():
                    User.objects.create_user(
                        username=email,
                        email=email,
                        password=password,
                        first_name=user_data['first_name'],
                        last_name=user_data['last_name'],
                        role=user_data['role'],
                        is_staff=user_data['is_staff'],
                        is_superuser=user_data['is_superuser'],
                    )
                    self.stdout.write(self.style.SUCCESS(f'Successfully created user: {email}'))
                else:
                    self.stdout.write(self.style.WARNING(f'User {email} already exists'))
            except IntegrityError as e:
                self.stdout.write(self.style.ERROR(f'Error creating {email}: {str(e)}'))

        self.stdout.write(self.style.SUCCESS('User seeding completed!'))
