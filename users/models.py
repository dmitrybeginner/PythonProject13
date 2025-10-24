import re
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models

from .managers import CustomUserManager

NULLABLE = {"blank": True, "null": True}

def validate_name_format(value):
    """Проверяет, что имя содержит только буквы."""
    if value and not re.match(r'^[a-zA-Zа-яА-ЯёЁ]*$', value):
        raise ValidationError('Имя может содержать только буквы.')


class CustomUser(AbstractUser):
    """
    Кастомная модель пользователя.
    Аутентификация по email.
    """
    username = None  # Убираем username, т.к. используем email
    email = models.EmailField(
        unique=True, verbose_name="email", help_text="Укажите почту"
    )

    first_name = models.CharField(
        max_length=50, verbose_name="имя", help_text="Укажите имя", validators=[validate_name_format], **NULLABLE
    )
    last_name = models.CharField(
        max_length=50, verbose_name="фамилия", help_text="Укажите фамилию", validators=[validate_name_format], **NULLABLE
    )
    
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = CustomUserManager()

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return self.email
