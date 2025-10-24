import hashlib
import os
import csv
import io
from django.http import FileResponse, HttpResponse
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from .models import Document
from .permissions import IsAdminUser
from .serializers import DocumentSerializer
from .tasks import send_admin_notification, send_user_notification, notify_external_service


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = (MultiPartParser, FormParser)

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Document.objects.none()
        if user.is_staff:
            return Document.objects.all()
        return Document.objects.filter(owner=user)

    @action(detail=False, methods=['get'], permission_classes=[IsAdminUser])
    def export_csv(self, request):
        """
        Exports all documents to a CSV file.
        """
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="documents.csv"'

        writer = csv.writer(response)
        writer.writerow(['ID', 'Owner Email', 'Filename', 'Status', 'Created At'])

        documents = Document.objects.select_related('owner').all()
        for doc in documents:
            writer.writerow([
                doc.id,
                doc.owner.email,
                os.path.basename(doc.file.name),
                doc.status,
                doc.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])

        return response

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        Provides a direct download link for the document's file.
        """
        document = self.get_object()
        file_handle = document.file.open()

        response = FileResponse(
            file_handle, 
            as_attachment=True, 
            filename=os.path.basename(document.file.name)
        )
        return response

    def _calculate_md5(self, file):
        """Вычисляет MD5-хэш для файла, читая его по частям."""
        hash_md5 = hashlib.md5()
        for chunk in file.chunks():
            hash_md5.update(chunk)
        file.seek(0)
        return hash_md5.hexdigest()

    def perform_create(self, serializer):
        uploaded_file = serializer.validated_data['file']
        file_hash = self._calculate_md5(uploaded_file)

        if Document.objects.filter(hash_file=file_hash).exists():
            raise ValidationError("Файл с таким содержимым уже существует.")

        document = serializer.save(hash_file=file_hash)
        send_admin_notification.delay(document.file.name, self.request.user.email)

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def approve(self, request, pk=None):
        """
        Одобрить документ.
        """
        document = self.get_object()
        document.status = Document.StatusChoices.APPROVED
        document.save()
        send_user_notification.delay(document.id, 'approved')
        notify_external_service.delay(document.id)
        return Response({'status': 'документ одобрен'}, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def reject(self, request, pk=None):
        """
        Отклонить документ.
        """
        document = self.get_object()
        document.status = Document.StatusChoices.REJECTED
        document.save()
        send_user_notification.delay(document.id, 'rejected')
        return Response({'status': 'документ отклонен'}, status=status.HTTP_200_OK)