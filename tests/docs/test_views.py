import os

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework import status
from docs.models import Document

User = get_user_model()


class DocumentTests(APITestCase):

    def setUp(self):
        self.user1 = User.objects.create_user(email='user1@example.com', password='password123')
        self.user2 = User.objects.create_user(email='user2@example.com', password='password123')
        self.client.force_authenticate(user=self.user1)
        self.file_content = b"file_content"
        self.upload_file = SimpleUploadedFile("file.txt", self.file_content, content_type="text/plain")

    @patch('docs.tasks.send_admin_notification.delay')
    def test_create_document(self, mock_send_admin_notification):
        url = '/api/documents/'
        data = {'file': self.upload_file}
        response = self.client.post(url, data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Document.objects.count(), 1)
        doc = Document.objects.get()
        self.assertEqual(doc.owner, self.user1)
        mock_send_admin_notification.assert_called_once_with(doc.file.name, self.user1.email)

    def test_list_documents(self):
        Document.objects.create(owner=self.user1, file=self.upload_file)
        # Create a document for another user to ensure it's not listed
        Document.objects.create(owner=self.user2, file=SimpleUploadedFile("file2.txt", b"content2"))

        url = '/api/documents/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return the document for user1
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['owner'], self.user1.email)

    def test_retrieve_own_document(self):
        document = Document.objects.create(owner=self.user1, file=self.upload_file)
        url = f'/api/documents/{document.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_cannot_retrieve_other_user_document(self):
        document = Document.objects.create(owner=self.user2, file=self.upload_file)
        url = f'/api/documents/{document.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_document(self):
        document = Document.objects.create(owner=self.user1, file=self.upload_file)
        url = f'/api/documents/{document.id}/'
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Document.objects.count(), 0)

    def test_download_document(self):
        document = Document.objects.create(owner=self.user1, file=self.upload_file)
        url = f'/api/documents/{document.id}/download/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        filename = os.path.basename(document.file.name)
        self.assertEqual(response.get('Content-Disposition'), f'attachment; filename="{filename}"')
        self.assertEqual(b''.join(response.streaming_content), self.file_content)

    def test_unauthorized_access(self):
        self.client.force_authenticate(user=None)
        url = '/api/documents/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_upload_invalid_file_type(self):
        url = '/api/documents/'
        invalid_file = SimpleUploadedFile("file.exe", b"danger", content_type="application/octet-stream")
        data = {'file': invalid_file}
        response = self.client.post(url, data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(MAX_UPLOAD_SIZE=10)
    def test_upload_file_too_large(self):
        url = '/api/documents/'
        large_file = SimpleUploadedFile("large_file.txt", b"this content is way too large", content_type="text/plain")
        data = {'file': large_file}
        response = self.client.post(url, data, format='multipart')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_duplicate_file_fails(self):
        url = '/api/documents/'
        data = {'file': self.upload_file}
        # First upload should succeed
        with patch('docs.tasks.send_admin_notification.delay'):
            response1 = self.client.post(url, data, format='multipart')
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Document.objects.count(), 1)

        # Rewind the file object to be able to read it again
        self.upload_file.seek(0)

        # Second upload of the same file should fail
        response2 = self.client.post(url, data, format='multipart')
        self.assertEqual(response2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Document.objects.count(), 1) # Count should still be 1


class DocumentAdminActionsTests(APITestCase):
    def setUp(self):
        self.regular_user = User.objects.create_user(email='regular@example.com', password='password')
        self.admin_user = User.objects.create_superuser(email='admin@example.com', password='password')
        self.document = Document.objects.create(
            owner=self.regular_user,
            file=SimpleUploadedFile("test_doc.txt", b"content")
        )

    @patch('docs.tasks.send_user_notification.delay')
    def test_approve_document_sends_notification(self, mock_send_notification):
        self.client.force_authenticate(user=self.admin_user)
        url = f'/api/documents/{self.document.id}/approve/'
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.StatusChoices.APPROVED)
        mock_send_notification.assert_called_once_with(self.document.id, 'approved')

    @patch('docs.tasks.send_user_notification.delay')
    def test_reject_document_sends_notification(self, mock_send_notification):
        self.client.force_authenticate(user=self.admin_user)
        url = f'/api/documents/{self.document.id}/reject/'
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.document.refresh_from_db()
        self.assertEqual(self.document.status, Document.StatusChoices.REJECTED)
        mock_send_notification.assert_called_once_with(self.document.id, 'rejected')

    def test_regular_user_cannot_approve_document(self):
        self.client.force_authenticate(user=self.regular_user)
        url = f'/api/documents/{self.document.id}/approve/'
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
