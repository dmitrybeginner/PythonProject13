from celery import shared_task
import logging
import requests
import os
from django.conf import settings
from django.core.mail import send_mail

from .models import Document

logger = logging.getLogger(__name__)


@shared_task
def send_email_notification(recipient_email, subject, message):
    """Асинхронно отправляет email-уведомление."""
    try:
        send_mail(
            subject,
            message,
            settings.EMAIL_HOST_USER,
            [recipient_email],
            fail_silently=False,
        )
        logger.info(f"Email sent successfully to {recipient_email}")
        return f"Email sending task to {recipient_email} completed."
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_email}: {e}")
        # Можно добавить логику повторной попытки, если нужно
        return f"Email sending task to {recipient_email} failed."


@shared_task
def send_admin_notification(document_name, owner_email):
    """Отправляет уведомление администратору о новом документе."""
    admin_email = settings.ADMIN_EMAIL
    subject = f"New document uploaded: {document_name}"
    message = f"User '{owner_email}' has uploaded a new document: '{document_name}'."
    
    # Вызываем другую задачу для отправки email
    send_email_notification.delay(admin_email, subject, message)
    logger.info(f"Queued admin notification for document '{document_name}'")
    return f"Admin notification task for document '{document_name}' queued."


@shared_task
def send_user_notification(document_id, status):
    """
    Отправляет пользователю уведомление об изменении статуса его документа.
    """
    try:
        document = Document.objects.select_related('owner').get(pk=document_id)
        if document.owner.email:
            subject = f"Status of your document '{document.file.name}' has been updated"
            message = (
                f"Dear {document.owner.first_name or document.owner.email},\n\n"
                f"The status of your document '{document.file.name}' has been changed to '{status}'."
            )
            send_email_notification.delay(document.owner.email, subject, message)
            logger.info(f"Queued user notification for document ID {document_id}")
            return f"User notification task for document ID {document_id} queued."
    except Document.DoesNotExist:
        logger.error(f"Document with ID {document_id} does not exist. Cannot send user notification.")
        return f"Document with ID {document_id} not found."
    except Exception as e:
        logger.error(f"Failed to queue user notification for document ID {document_id}: {e}")
        return f"Failed to queue user notification for document ID {document_id}."


@shared_task
def notify_external_service(document_id):
    """Отправляет уведомление о документе на внешний сервис."""
    try:
        document = Document.objects.select_related('owner').get(pk=document_id)
        payload = {
            'document_id': document.id,
            'owner_email': document.owner.email,
            'file_name': os.path.basename(document.file.name),
            'status': document.status,
            'approved_at': document.created_at.isoformat() # Пример, лучше иметь поле updated_at
        }
        
        response = requests.post('https://httpbin.org/post', json=payload, timeout=10)
        response.raise_for_status() # Вызовет исключение для 4xx/5xx ответов
        
        logger.info(f"Successfully notified external service for document ID {document_id}")
        return f"External notification for doc {document_id} successful."
    except Document.DoesNotExist:
        logger.error(f"Document with ID {document_id} does not exist. Cannot notify external service.")
        return f"Document with ID {document_id} not found."
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to notify external service for document ID {document_id}: {e}")
        # Здесь можно добавить логику повторных попыток
        return f"External notification for doc {document_id} failed."
