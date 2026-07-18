from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.mail import send_mail
from django.core.signing import (
    BadSignature,
    SignatureExpired,
    TimestampSigner,
)

User = get_user_model()

signer = TimestampSigner()

EMAIL_VERIFICATION_TOKEN_MAX_AGE = 60 * 60 * 24
PASSWORD_RESET_TOKEN_MAX_AGE = 60 * 60 * 24


def create_user(
    *,
    email,
    username,
    password,
    nom='',
    prenom='',
    role=None,
    is_active=False,
    is_email_verified=False,
):
    user = User(
        email=email,
        username=username,
        nom=nom,
        prenom=prenom,
        role=role if role is not None else User.Role.UTILISATEUR,
        is_active=is_active,
        is_email_verified=is_email_verified,
    )

    user.set_password(password)
    user.save()

    return user


def update_user_profile(user, validated_data):
    for attr, value in validated_data.items():
        setattr(user, attr, value)

    user.save(
        update_fields=list(validated_data.keys())
    )

    return user


def change_password(user, attrs):
    user.set_password(attrs['new_password'])
    user.save()

    return user


def _generate_token(user, action):
    payload = {
        'user_id': user.pk,
        'action': action,
    }

    return signer.sign_object(payload)


def _decode_token(token, action, max_age):
    try:
        payload = signer.unsign_object(
            token,
            max_age=max_age,
        )

    except SignatureExpired as exc:
        raise ValueError(
            'Token has expired.'
        ) from exc

    except BadSignature as exc:
        raise ValueError(
            'Invalid token.'
        ) from exc

    if payload.get('action') != action:
        raise ValueError(
            'Invalid token.'
        )

    user_id = payload.get('user_id')

    try:
        return User.objects.get(
            pk=user_id
        )

    except User.DoesNotExist as exc:
        raise ValueError(
            'User not found.'
        ) from exc


def generate_email_verification_token(user):
    return _generate_token(
        user,
        'verify_email',
    )


def generate_password_reset_token(user):
    return _generate_token(
        user,
        'password_reset',
    )


def send_verification_email(request, user):
    token = generate_email_verification_token(user)

    query_string = urlencode({
        'token': token,
    })

    verification_url = (
        f'{settings.FRONTEND_URL}'
        f'/verify-email?{query_string}'
    )

    user_name = (
        user.get_full_name()
        or user.username
        or user.email
    )

    subject = 'Verify your email address'

    message = (
        f'Hello {user_name},\n\n'
        'Thank you for creating an account on '
        'API Performance Platform.\n\n'
        'Please verify your email address by opening '
        'the link below:\n\n'
        f'{verification_url}\n\n'
        'This link is valid for 24 hours.\n\n'
        'If you did not create this account, '
        'you can ignore this email.'
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )

    return token


def send_password_reset_email(request, user):
    token = generate_password_reset_token(user)

    query_string = urlencode({
        'token': token,
    })

    reset_url = (
        f'{settings.FRONTEND_URL}'
        f'/reset-password?{query_string}'
    )

    user_name = (
        user.get_full_name()
        or user.username
        or user.email
    )

    subject = 'Reset your password'

    message = (
        f'Hello {user_name},\n\n'
        'A password reset was requested for your account.\n\n'
        'Open the link below to choose a new password:\n\n'
        f'{reset_url}\n\n'
        'This link is valid for 24 hours.\n\n'
        'If you did not request a password reset, '
        'you can ignore this email.'
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )

    return token


def verify_email_token(token):
    user = _decode_token(
        token,
        'verify_email',
        EMAIL_VERIFICATION_TOKEN_MAX_AGE,
    )

    user.is_email_verified = True
    user.is_active = True

    user.save(
        update_fields=[
            'is_email_verified',
            'is_active',
        ]
    )

    return user


def reset_password_with_token(
    token,
    new_password,
):
    if not new_password:
        raise ValueError(
            'New password must be provided.'
        )

    validate_password(new_password)

    user = _decode_token(
        token,
        'password_reset',
        PASSWORD_RESET_TOKEN_MAX_AGE,
    )

    user.set_password(new_password)
    user.save()

    return user


def _verify_google_id_token(id_token):
    try:
        import requests

    except ImportError as exc:
        raise RuntimeError(
            'The "requests" package is required '
            'to verify Google ID tokens.'
        ) from exc

    response = requests.get(
        'https://oauth2.googleapis.com/tokeninfo',
        params={
            'id_token': id_token,
        },
        timeout=5,
    )

    if response.status_code != 200:
        raise ValueError(
            'Invalid Google ID token.'
        )

    return response.json()


def _generate_unique_username(email):
    base_username = (
        email
        .split('@')[0]
        .replace(' ', '')
    )

    username = base_username
    suffix = 1

    while User.objects.filter(
        username=username
    ).exists():
        username = f'{base_username}{suffix}'
        suffix += 1

    return username


def google_authenticate_or_create(
    id_token,
    request=None,
):
    info = _verify_google_id_token(id_token)

    email = info.get('email')

    email_verified = (
        info.get('email_verified')
        in (
            'true',
            True,
            '1',
        )
    )

    given_name = (
        info.get('given_name')
        or ''
    )

    family_name = (
        info.get('family_name')
        or ''
    )

    if not email:
        raise ValueError(
            'Google token did not contain an email.'
        )

    if not email_verified:
        raise ValueError(
            'Google email address is not verified.'
        )

    try:
        user = User.objects.get(
            email__iexact=email
        )

        created = False

        fields_to_update = []

        if not user.is_email_verified:
            user.is_email_verified = True

            fields_to_update.append(
                'is_email_verified'
            )

        if not user.is_active:
            user.is_active = True

            fields_to_update.append(
                'is_active'
            )

        if fields_to_update:
            user.save(
                update_fields=fields_to_update
            )

    except User.DoesNotExist:
        username = _generate_unique_username(
            email
        )

        user = User(
            email=email,
            username=username,
            nom=family_name,
            prenom=given_name,
            role=User.Role.UTILISATEUR,
            is_active=True,
            is_email_verified=True,
        )

        user.set_unusable_password()
        user.save()

        created = True  

    return user, created