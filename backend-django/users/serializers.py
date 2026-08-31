from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.tokens import RefreshToken

from .models import CustomUser
from .services import change_password, create_user, reset_password_with_token, send_password_reset_email, send_verification_email, update_user_profile


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    def validate(self, attrs):
        user = authenticate(email=attrs.get('email'), password=attrs.get('password'))
        if not user or not user.is_active:
            raise serializers.ValidationError('Unable to log in with provided credentials.')
        attrs['user'] = user
        return attrs






class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, style={'input_type': 'password'})
    confirm_password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        validate_password(attrs['new_password'])
        return attrs


class GoogleAuthSerializer(serializers.Serializer):
    id_token = serializers.CharField()






# class ChangePasswordSerializer(serializers.Serializer):
#     old_password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
#     new_password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
#     new_password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

#     def validate(self, attrs):
#         if attrs['new_password'] != attrs['new_password2']:
#             raise serializers.ValidationError({'new_password2': 'New passwords must match.'})
#         validate_password(attrs['new_password'])
#         return attrs

#     def save(self, **kwargs):
#         user = self.context['request'].user
#         change_password(user, attrs=self.validated_data)
#         return user

class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    new_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    new_password2 = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    def validate_old_password(self, value):
        user = self.context['request'].user

        if not user.check_password(value):
            raise serializers.ValidationError(
                'Ancien mot de passe incorrect.'
            )

        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password2']:
            raise serializers.ValidationError({
                'new_password2':
                    'Les nouveaux mots de passe ne correspondent pas.'
            })

        if attrs['old_password'] == attrs['new_password']:
            raise serializers.ValidationError({
                'new_password':
                    "Le nouveau mot de passe doit être différent de l'ancien."
            })

        validate_password(
            attrs['new_password'],
            user=self.context['request'].user
        )

        return attrs



# class ChangePasswordSerializer(serializers.Serializer):
#     old_password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
#     new_password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
#     new_password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

#     def validate(self, attrs):
#         if attrs['new_password'] != attrs['new_password2']:
#             raise serializers.ValidationError({'new_password2': 'New passwords must match.'})
#         validate_password(attrs['new_password'])
#         return attrs

#     def save(self, **kwargs):
#         user = self.context['request'].user
#         change_password(user, attrs=self.validated_data)
#         return user






# class UserSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = CustomUser
#         fields = [
#             'id',
#             'email',
#             'username',
#             'nom',
#             'prenom',
#             'role',
#             'created_at',
#             'updated_at',
#             'is_active',
#         ]
#         read_only_fields = ['id', 'role', 'created_at', 'updated_at', 'is_active']


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = [
            'id',
            'email',
            'username',
            'nom',
            'prenom',
            'role',
            'is_email_verified',
            'created_at',
            'updated_at',
            'is_active',
        ]
        read_only_fields = ['id', 'role', 'is_email_verified', 'created_at', 'updated_at', 'is_active']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    role = serializers.ChoiceField(choices=CustomUser.Role.choices, required=False)

    class Meta:
        model = CustomUser
        fields = ['id', 'email', 'username', 'nom', 'prenom', 'role', 'password', 'password2']
        extra_kwargs = {
            'email': {'required': True},
            'username': {'required': True},
        }

    def validate_email(self, value):
        user = CustomUser.objects.filter(email__iexact=value).first()
        if user:
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password2': 'Password fields did not match.'})
        validate_password(attrs['password'])
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        role = validated_data.pop('role', CustomUser.Role.UTILISATEUR)
        request = self.context.get('request')

        if role == CustomUser.Role.ADMIN:
            if not request or not request.user.is_authenticated or request.user.role != CustomUser.Role.ADMIN:
                raise PermissionDenied('Only an admin user can assign the ADMIN role.')

        if not request or not request.user.is_authenticated or request.user.role != CustomUser.Role.ADMIN:
            validated_data['role'] = CustomUser.Role.UTILISATEUR
        else:
            validated_data['role'] = role

        return create_user(**validated_data)


# class RegisterSerializer(serializers.ModelSerializer):
#     password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
#     password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
#     role = serializers.ChoiceField(choices=CustomUser.Role.choices, required=False)

#     class Meta:
#         model = CustomUser
#         fields = ['id', 'email', 'username', 'nom', 'prenom', 'role', 'password', 'password2']
#         extra_kwargs = {
#             'email': {'required': True},
#             'username': {'required': True},
#         }

#     def validate_email(self, value):
#         if CustomUser.objects.filter(email__iexact=value).exists():
#             raise serializers.ValidationError('A user with this email already exists.')
#         return value

#     def validate(self, attrs):
#         if attrs['password'] != attrs['password2']:
#             raise serializers.ValidationError({'password2': 'Password fields did not match.'})
#         validate_password(attrs['password'])
#         return attrs

#     def create(self, validated_data):
#         validated_data.pop('password2')
#         role = validated_data.pop('role', CustomUser.Role.UTILISATEUR)
#         request = self.context.get('request')

#         if role == CustomUser.Role.ADMIN:
#             if not request or not request.user.is_authenticated or request.user.role != CustomUser.Role.ADMIN:
#                 raise PermissionDenied('Only an admin user can assign the ADMIN role.')

#         if not request or not request.user.is_authenticated or request.user.role != CustomUser.Role.ADMIN:
#             validated_data['role'] = CustomUser.Role.UTILISATEUR

#         return create_user(**validated_data)



class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate(self, attrs):
        self.token = attrs["refresh"]
        return attrs

    def save(self, **kwargs):
        try:
            RefreshToken(self.token).blacklist()
        except Exception:
            raise serializers.ValidationError("Token invalide ou déjà blacklisté.")



# class LogoutSerializer(serializers.Serializer):
#     refresh = serializers.CharField()

#     def validate(self, attrs):
#         self.token = attrs['refresh']
#         return attrs

#     def save(self, **kwargs):
#         try:
#             RefreshToken(self.token).blacklist()
#         except Exception:
#             raise serializers.ValidationError('Invalid or already blacklisted token.')



class UpdateProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)

    class Meta:
        model = CustomUser
        fields = ['email', 'username', 'nom', 'prenom']

    def validate_email(self, value):
        user = self.instance
        if CustomUser.objects.exclude(pk=user.pk).filter(email__iexact=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def update(self, instance, validated_data):
        return update_user_profile(instance, validated_data)



# class UpdateProfileSerializer(serializers.ModelSerializer):
#     email = serializers.EmailField(required=True)

#     class Meta:
#         model = CustomUser
#         fields = ['email', 'username', 'nom', 'prenom']

#     def validate_email(self, value):
#         user = self.instance
#         if CustomUser.objects.exclude(pk=user.pk).filter(email__iexact=value).exists():
#             raise serializers.ValidationError('A user with this email already exists.')
#         return value

#     def update(self, instance, validated_data):
#         return update_user_profile(instance, validated_data)





# serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model

User = get_user_model()

class UserDashboardSerializer(serializers.ModelSerializer):
    auth_provider = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'nom',
            'prenom',
            'full_name',
            'role',
            'is_email_verified',
            'auth_provider',
            'api_calls_count',
            'created_at',
            'last_login',
        ]
        read_only_fields = fields

    def get_full_name(self, obj):
        return obj.get_full_name()

    def get_auth_provider(self, obj):
        return "Google" if not obj.has_usable_password() else "Password"


