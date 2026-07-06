from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.urls import reverse
from django.contrib.auth.password_validation import validate_password
from urllib.parse import quote, unquote

User = get_user_model()

signer = TimestampSigner()
EMAIL_VERIFICATION_TOKEN_MAX_AGE = 60 * 60 * 24
PASSWORD_RESET_TOKEN_MAX_AGE = 60 * 60 * 24


def create_user(*, email, username, password, nom='', prenom='', role=None, is_active=False, is_email_verified=False):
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
    user.save(update_fields=validated_data.keys())
    return user


def change_password(user, attrs):
    user.set_password(attrs['new_password'])
    user.save()
    return user


def _generate_token(user, action):
    payload = {'user_id': user.pk, 'action': action}
    return quote(signer.sign_object(payload))


def _decode_token(token, action, max_age):
    try:
        payload = signer.unsign_object(unquote(token), max_age=max_age)
    except SignatureExpired:
        raise ValueError('Token has expired.')
    except BadSignature:
        raise ValueError('Invalid token.')

    if payload.get('action') != action:
        raise ValueError('Invalid token.')

    return User.objects.get(pk=payload.get('user_id'))


def generate_email_verification_token(user):
    return _generate_token(user, 'verify_email')


def generate_password_reset_token(user):
    return _generate_token(user, 'password_reset')


def send_verification_email(request, user):
    token = generate_email_verification_token(user)
    url = request.build_absolute_uri(reverse('auth-verify-email', args=[token]))
    subject = 'Verify your email address'
    message = (
        f'Please verify your email by visiting the link below:\n\n{url}\n\n'
        'If you did not create an account, please ignore this message.'
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
    return token


def send_password_reset_email(request, user):
    token = generate_password_reset_token(user)
    url = request.build_absolute_uri(reverse('auth-password-reset-confirm'))
    subject = 'Reset your password'
    message = (
        f'You can reset your password using the token below or by sending a POST request to {url}:\n\n'
        f'Token: {token}\n\n'
        'If you did not request a password reset, please ignore this message.'
    )
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)
    return token


def verify_email_token(token):
    user = _decode_token(token, 'verify_email', EMAIL_VERIFICATION_TOKEN_MAX_AGE)
    user.is_email_verified = True
    user.is_active = True
    user.save(update_fields=['is_email_verified', 'is_active'])
    return user


def reset_password_with_token(token, new_password):
    if not new_password:
        raise ValueError('New password must be provided.')
    validate_password(new_password)
    user = _decode_token(token, 'password_reset', PASSWORD_RESET_TOKEN_MAX_AGE)
    user.set_password(new_password)
    user.save()
    return user


def _verify_google_id_token(id_token):
    """Verify Google ID token by calling Google's tokeninfo endpoint.

    Returns token info dict on success or raises ValueError.
    """
    try:
        import requests
    except Exception as exc:
        raise RuntimeError('The "requests" package is required to verify Google ID tokens.') from exc

    resp = requests.get('https://oauth2.googleapis.com/tokeninfo', params={'id_token': id_token}, timeout=5)
    if resp.status_code != 200:
        raise ValueError('Invalid Google ID token.')
    return resp.json()


def google_authenticate_or_create(id_token, request=None):
    """Verify the Google ID token, then return (user, created)

    - If an existing user with that email exists, return it.
    - Otherwise create a new user with verified email and active state.
    """
    info = _verify_google_id_token(id_token)

    # Basic required fields from Google's tokeninfo
    email = info.get('email')
    email_verified = info.get('email_verified') in ('true', True, '1')
    given_name = info.get('given_name') or ''
    family_name = info.get('family_name') or ''

    if not email:
        raise ValueError('Google token did not contain an email.')

    try:
        user = User.objects.get(email__iexact=email)
        created = False
    except User.DoesNotExist:
        # create new user
        username = email.split('@')[0]
        password = User.objects.make_random_password()
        user = create_user(
            email=email,
            username=username,
            password=password,
            nom=family_name,
            prenom=given_name,
            role=User.Role.UTILISATEUR,
            is_active=True,
            is_email_verified=True,
        )
        created = True

    return user, created
