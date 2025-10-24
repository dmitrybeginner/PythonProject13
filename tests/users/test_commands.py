import io
from unittest.mock import patch
from django.core.management import call_command
from django.test import TestCase
from django.contrib.auth import get_user_model

User = get_user_model()

class CSUCommandTests(TestCase):

    def test_csu_command_success(self):
        """Test that the csu command creates a superuser successfully."""
        email = "admin@example.com"
        password = "supersecret"

        with patch.dict('os.environ', {'SUPERUSER_EMAIL': email, 'SUPERUSER_PASSWORD': password}):
            # Redirect stdout to check the output message
            out = io.StringIO()
            call_command('csu', stdout=out)

            self.assertTrue(User.objects.filter(email=email, is_superuser=True).exists())
            self.assertIn(f'Successfully created superuser {email}', out.getvalue())

    def test_csu_command_user_already_exists(self):
        """Test that the csu command does not create a user if one already exists."""
        email = "admin@example.com"
        password = "supersecret"
        User.objects.create_superuser(email=email, password=password)

        with patch.dict('os.environ', {'SUPERUSER_EMAIL': email, 'SUPERUSER_PASSWORD': password}):
            out = io.StringIO()
            call_command('csu', stdout=out)

            # Ensure no new user was created
            self.assertEqual(User.objects.count(), 1)
            self.assertIn(f'Superuser with email {email} already exists.', out.getvalue())

    def test_csu_command_missing_env_vars(self):
        """Test that the command fails gracefully if environment variables are not set."""
        out = io.StringIO()
        # Ensure env vars are not set
        with patch.dict('os.environ', {}, clear=True):
            call_command('csu', stdout=out)

        self.assertEqual(User.objects.count(), 0)
        self.assertIn('SUPERUSER_EMAIL and SUPERUSER_PASSWORD must be set', out.getvalue())
