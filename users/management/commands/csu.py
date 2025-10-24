import os
from django.core.management.base import BaseCommand
from users.models import CustomUser

class Command(BaseCommand):
    """
    Django-команда для создания суперпользователя.
    Использует переменные окружения для учетных данных.
    """
    help = 'Creates a superuser from environment variables.'

    def handle(self, *args, **options):
        email = os.getenv('SUPERUSER_EMAIL')
        password = os.getenv('SUPERUSER_PASSWORD')

        if not email or not password:
            self.stdout.write(self.style.ERROR(
                'SUPERUSER_EMAIL and SUPERUSER_PASSWORD must be set in environment variables.'
            ))
            return

        if CustomUser.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(
                f'Superuser with email {email} already exists.'
            ))
        else:
            CustomUser.objects.create_superuser(email=email, password=password)
            self.stdout.write(self.style.SUCCESS(
                f'Successfully created superuser {email}'
            ))
