from django.contrib import admin
from .models import Document
from .tasks import send_email_notification

def send_status_notification(document):
    """Helper function to send email notification."""
    if document.owner.email:
        subject = f"Status of your document '{document.file.name}' has been updated"
        message = (
            f"Dear {document.owner.first_name or document.owner.email},\n\n"
            f"The status of your document '{document.file.name}' has been changed to '{document.get_status_display()}'."
        )
        send_email_notification.delay(document.owner.email, subject, message)

@admin.action(description='Approve selected documents')
def approve_documents(modeladmin, request, queryset):
    queryset.update(status='approved')
    for doc in queryset:
        send_status_notification(doc)
    modeladmin.message_user(request, f"{queryset.count()} documents were successfully approved.")

@admin.action(description='Reject selected documents')
def reject_documents(modeladmin, request, queryset):
    queryset.update(status='rejected')
    for doc in queryset:
        send_status_notification(doc)
    modeladmin.message_user(request, f"{queryset.count()} documents were successfully rejected.")

@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'owner', 'file', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('owner__username', 'file')
    actions = [approve_documents, reject_documents]
    readonly_fields = ('owner', 'created_at')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('owner')