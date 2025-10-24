from rest_framework import serializers
from .models import Document
from .validators import validate_file_size, validate_file_type

class DocumentSerializer(serializers.ModelSerializer):
    """
    Сериализатор для модели Document.
    Выполняет валидацию файла и автоматически определяет владельца.
    """
    owner = serializers.ReadOnlyField(source='owner.email')

    class Meta:
        model = Document
        fields = ('id', 'owner', 'file', 'status', 'created_at')
        read_only_fields = ('status', 'created_at')

    def validate_file(self, value):
        """Проверяем тип и размер файла."""
        validate_file_type(value)
        validate_file_size(value)
        return value

    def create(self, validated_data):
        """Присваиваем текущего пользователя как владельца."""
        validated_data['owner'] = self.context['request'].user
        return super().create(validated_data)