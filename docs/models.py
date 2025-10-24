from django.conf import settings
from django.db import models

class Document(models.Model):

    class StatusChoices(models.TextChoices):
        UPLOADED = 'uploaded', 'Uploaded'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='documents')
    file = models.FileField(upload_to='documents/')
    status = models.CharField(
        max_length=10,
        choices=StatusChoices.choices,
        default=StatusChoices.UPLOADED
    )
    created_at = models.DateTimeField(auto_now_add=True)
    hash_file = models.CharField(max_length=32, blank=True, null=True, verbose_name="MD5 Hash")

    def __str__(self):
        return f'{self.owner.email} - {self.file.name}'

    def delete(self, *args, **kwargs):
        """Переопределение метода delete для удаления файла с диска."""
        storage, path = self.file.storage, self.file.path
        super(Document, self).delete(*args, **kwargs)
        storage.delete(path)