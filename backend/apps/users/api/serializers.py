from django.contrib.auth import authenticate
from rest_framework import serializers
from apps.users.models import User
from apps.activity_logs.services import create_log
from apps.activity_logs.models import ActivityLog
from rest_framework.exceptions import PermissionDenied

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        user = authenticate(
            username=email,
            password=password
        )

        if not user:
            raise serializers.ValidationError(
                'Email ou senha inválidos'
            )

        attrs['user'] = user
        return attrs


class MeSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            'id',
            'name',
            'email',
            'role',
            'position',
            'telephone',
            'profile_image_url',
        ]


class UserListSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            'id',
            'name',
            'email',
            'role',
            'position',
            'is_active',
        ]


class CreateUserSerializer(serializers.ModelSerializer):

    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            'name',
            'email',
            'password',
            'role',
            'position',
            'telephone',
        ]

    def create(self, validated_data):

        password = validated_data.pop('password')

        user = User.objects.create_user(
            password=password,
            **validated_data
        )

        create_log(
            user=self.context['request'].user,
            action_type=ActivityLog.ActionChoices.CREATE,
            entity_type=ActivityLog.EntityChoices.USER,
            entity_id=user.id,
            description=f'{self.context["request"].user.name} criou um novo usuário',
            icon='👤'
        )
        return user


class UpdateUserSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            'name',
            'position',
            'telephone',
            'profile_image_url',
            'role',
        ]

    def validate_role(self, value):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            raise PermissionDenied('Autenticação necessária.')

        if request.user.role != 'ADMIN':
            raise PermissionDenied(
                'Apenas administradores podem alterar o papel de um usuário.'
            )

        if self.instance and self.instance.id == request.user.id:
            # No-op: enviar o mesmo papel do usuário é permitido
            # (ex.: frontend envia todos os campos no PATCH).
            if self.instance.role == value:
                return value
            raise PermissionDenied(
                'Você não pode alterar seu próprio papel.'
            )

        return value

class MessageSerializer(serializers.Serializer):
    message = serializers.CharField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=1)
