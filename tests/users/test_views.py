from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()


class UserAuthTests(APITestCase):

    def setUp(self):
        self.user_data = {
            'email': 'test@example.com',
            'password': 'strongpassword123'
        }

    def test_user_registration(self):
        """
        Ensure we can create a new user using the correct endpoint and data.
        """
        url = '/api/users/'  # The correct URL is the list view of the ViewSet
        response = self.client.post(url, self.user_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.count(), 1)
        self.assertEqual(User.objects.get().email, self.user_data['email'])

    def test_user_login_and_token_refresh(self):
        """
        Ensure a registered user can log in and refresh their token.
        """
        # First, create the user
        User.objects.create_user(**self.user_data)

        # Test login (token obtain)
        login_url = '/api/token/'
        login_response = self.client.post(login_url, self.user_data, format='json')
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertIn('access', login_response.data)
        self.assertIn('refresh', login_response.data)

        # Test token refresh
        refresh_url = '/api/token/refresh/'
        refresh_data = {'refresh': login_response.data['refresh']}
        refresh_response = self.client.post(refresh_url, refresh_data, format='json')
        self.assertEqual(refresh_response.status_code, status.HTTP_200_OK)
        self.assertIn('access', refresh_response.data)

    def test_profile_access(self):
        """
        Ensure an authenticated user can access their own profile but not a list of all users.
        """
        user = User.objects.create_user(**self.user_data)
        self.client.force_authenticate(user=user)

        # Accessing the detail view for the user should work
        profile_url = f'/api/users/{user.id}/'
        response = self.client.get(profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], user.email)

        # Accessing the list view should also work, but only return the user themselves
        list_url = '/api/users/'
        list_response = self.client.get(list_url)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]['email'], user.email)

    def test_unauthenticated_access_to_profile(self):
        """
        Ensure unauthenticated users cannot access profile information.
        """
        # Create a user so the endpoint exists
        user = User.objects.create_user(**self.user_data)

        url = f'/api/users/{user.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_own_profile(self):
        """
        Ensure an authenticated user can update their own profile.
        """
        user = User.objects.create_user(**self.user_data)
        self.client.force_authenticate(user=user)

        update_url = f'/api/users/{user.id}/'
        update_data = {'first_name': 'Test', 'last_name': 'User'}
        response = self.client.patch(update_url, update_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertEqual(user.first_name, 'Test')
        self.assertEqual(user.last_name, 'User')

    def test_admin_can_list_all_users(self):
        """
        Ensure an admin user can list all users.
        """
        # Create a regular user and an admin user
        User.objects.create_user(email='user1@example.com', password='password')
        admin_user = User.objects.create_superuser(email='admin@example.com', password='password')

        self.client.force_authenticate(user=admin_user)
        
        list_url = '/api/users/'
        response = self.client.get(list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)  # Should see both users
