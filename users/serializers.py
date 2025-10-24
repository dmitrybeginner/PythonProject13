from rest_framework import serializers
from .models import CustomUser


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Сериализатор для создания пользователя (регистрации).
    """
    password = serializers.CharField(write_only=True)

    def create(self, validated_data):
        """Хеширует пароль при создании пользователя."""
        user = CustomUser.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password']
        )
        return user

    class Meta:
        model = CustomUser
        fields = ('id', 'email', 'password')


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Сериализатор для просмотра и редактирования профиля пользователя.
    """

    class Meta:
        model = CustomUser
        fields = ('id', 'email', 'first_name', 'last_name')
