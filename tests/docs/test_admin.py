from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.admin.sites import AdminSite
from unittest.mock import patch, Mock

from docs.models import Document
from docs.admin import DocumentAdmin, approve_documents, reject_documents

User = get_user_model()

class DocumentAdminTests(TestCase):

    def setUp(self):
        self.site = AdminSite()
        self.model_admin = DocumentAdmin(model=Document, admin_site=self.site)
        self.user = User.objects.create_user(email='test@example.com', password='password')
        self.admin_user = User.objects.create_superuser(email='admin@example.com', password='password')
        
        self.doc1 = Document.objects.create(owner=self.user, file='doc1.txt', status=Document.StatusChoices.UPLOADED)
        self.doc2 = Document.objects.create(owner=self.user, file='doc2.txt', status=Document.StatusChoices.UPLOADED)
        
        self.queryset = Document.objects.all()
        self.request = Mock()
        self.request.user = self.admin_user

    @patch('docs.admin.send_email_notification.delay')
    def test_approve_documents_action(self, mock_send_notification):
        """Test that the approve_documents admin action works correctly."""
        approve_documents(self.model_admin, self.request, self.queryset)

        # Check that statuses are updated
        self.doc1.refresh_from_db()
        self.doc2.refresh_from_db()
        self.assertEqual(self.doc1.status, Document.StatusChoices.APPROVED)
        self.assertEqual(self.doc2.status, Document.StatusChoices.APPROVED)

        # Check that notifications were sent for each document
        self.assertEqual(mock_send_notification.call_count, 2)

    @patch('docs.admin.send_email_notification.delay')
    def test_reject_documents_action(self, mock_send_notification):
        """Test that the reject_documents admin action works correctly."""
        reject_documents(self.model_admin, self.request, self.queryset)

        # Check that statuses are updated
        self.doc1.refresh_from_db()
        self.doc2.refresh_from_db()
        self.assertEqual(self.doc1.status, Document.StatusChoices.REJECTED)
        self.assertEqual(self.doc2.status, Document.StatusChoices.REJECTED)

        # Check that notifications were sent for each document
        self.assertEqual(mock_send_notification.call_count, 2)
