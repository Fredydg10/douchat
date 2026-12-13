from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model


class EmailBackend(ModelBackend):
    """Permite iniciar sesión con email en lugar de username"""

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        try:
            # Intentar buscar por email, si falla por username
            user = UserModel.objects.get(email=username)
        except UserModel.DoesNotExist:
            try:
                user = UserModel.objects.get(username=username)
            except UserModel.DoesNotExist:
                return None
        except UserModel.MultipleObjectsReturned:
            user = UserModel.objects.filter(email=username).first()

        if user and user.check_password(password):
            return user
        return None