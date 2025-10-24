from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.conf import settings

from docs.models import Document
from docs.tasks import (
    send_email_notification,
    send_admin_notification,
    send_user_notification,
)

User = get_user_model()


class TaskTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email='testuser@example.com',
            password='password',
            first_name='Test'
        )
        self.document = Document.objects.create(
            owner=self.user,
            file='documents/testfile.txt'
        )

    @patch('docs.tasks.send_mail')
    def test_send_email_notification_success(self, mock_send_mail):
        """Test that the send_email_notification task calls send_mail correctly."""
        subject = "Test Subject"
        message = "Test Message"
        recipient = "recipient@example.com"

        result = send_email_notification(recipient, subject, message)

        mock_send_mail.assert_called_once_with(
            subject,
            message,
            settings.EMAIL_HOST_USER,
            [recipient],
            fail_silently=False,
        )
        self.assertEqual(result, f"Email sending task to {recipient} completed.")

    @patch('docs.tasks.logger.error')
    @patch('docs.tasks.send_mail', side_effect=Exception("SMTP Error"))
    def test_send_email_notification_failure(self, mock_send_mail, mock_logger):
        """Test that errors during email sending are caught and logged."""
        recipient = "recipient@example.com"
        result = send_email_notification(recipient, "subject", "message")

        mock_send_mail.assert_called_once()
        mock_logger.assert_called_once_with(f"Failed to send email to {recipient}: SMTP Error")
        self.assertEqual(result, f"Email sending task to {recipient} failed.")

    @patch('docs.tasks.send_email_notification.delay')
    def test_send_admin_notification(self, mock_delay):
        """Test that send_admin_notification queues the correct email task."""
        doc_name = "test.pdf"
        owner_email = "owner@example.com"
        expected_subject = f"New document uploaded: {doc_name}"
        expected_message = f"User '{owner_email}' has uploaded a new document: '{doc_name}'."

        send_admin_notification(doc_name, owner_email)

        mock_delay.assert_called_once_with(
            settings.ADMIN_EMAIL,
            expected_subject,
            expected_message
        )

    @patch('docs.tasks.send_email_notification.delay')
    def test_send_user_notification_success(self, mock_delay):
        """Test that send_user_notification queues the correct email for an approved status."""
        status = "approved"
        send_user_notification(self.document.id, status)

        expected_subject = f"Status of your document '{self.document.file.name}' has been updated"
        expected_message = (
            f"Dear {self.user.first_name}," # Should use first_name
            f"\n\nThe status of your document '{self.document.file.name}' has been changed to '{status}'."
        )

        mock_delay.assert_called_once_with(
            self.user.email,
            expected_subject,
            expected_message
        )

    @patch('docs.tasks.logger.error')
    @patch('docs.tasks.send_email_notification.delay')
    def test_send_user_notification_document_not_found(self, mock_delay, mock_logger):
        """Test that a non-existent document ID is handled correctly."""
        non_existent_id = 999
        result = send_user_notification(non_existent_id, "approved")

        mock_delay.assert_not_called()
        mock_logger.assert_called_once_with(f"Document with ID {non_existent_id} does not exist. Cannot send user notification.")
        self.assertEqual(result, f"Document with ID {non_existent_id} not found.")
