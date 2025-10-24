from rest_framework import viewsets, permissions
from .models import CustomUser
from .serializers import UserCreateSerializer, UserProfileSerializer

class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet для создания, просмотра и редактирования пользователей.
    - `create`: Регистрация нового пользователя (доступно всем).
    - `retrieve`, `update`, `partial_update`: Просмотр и редактирование
      собственного профиля (требуется аутентификация).
    - `list`: Просмотр списка всех пользователей (только для администраторов).
    """
    queryset = CustomUser.objects.all()

    def get_serializer_class(self):
        """Выбирает сериализатор в зависимости от действия."""
        if self.action == 'create':
            return UserCreateSerializer
        return UserProfileSerializer

    def get_permissions(self):
        """Выбирает права доступа в зависимости от действия."""
        if self.action == 'create':
            self.permission_classes = [permissions.AllowAny]
        else:
            # Для list, retrieve, update, destroy и т.д.
            self.permission_classes = [permissions.IsAuthenticated]
        return super().get_permissions()

    def get_queryset(self):
        """
        Ограничивает queryset для не-администраторов,
        чтобы они видели только свой профиль.
        """
        user = self.request.user
        if user.is_authenticated and not user.is_staff:
            return CustomUser.objects.filter(pk=user.pk)
        return super().get_queryset()