import base64
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def _fernet():
    key = getattr(settings, "DOITNOW_CREDENTIAL_ENCRYPTION_KEY", "")
    if not key:
        raise ImproperlyConfigured("DOITNOW_CREDENTIAL_ENCRYPTION_KEY must be configured before storing provider credentials.")
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, TypeError, UnicodeEncodeError) as exc:
        raise ImproperlyConfigured("DOITNOW_CREDENTIAL_ENCRYPTION_KEY is not a valid Fernet key.") from exc


def encrypt_secret(value):
    if not value:
        return ""
    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_secret(value):
    if not value:
        return ""
    try:
        return _fernet().decrypt(value.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, UnicodeEncodeError) as exc:
        raise ImproperlyConfigured("A provider credential could not be decrypted. Check the credential encryption key and restore the original key if it changed.") from exc
