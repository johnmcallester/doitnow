from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


def _backup_fernet():
    key = getattr(settings, "DOITNOW_BACKUP_ENCRYPTION_KEY", "")
    if not key:
        raise ImproperlyConfigured("DOITNOW_BACKUP_ENCRYPTION_KEY must be configured before creating or restoring backups.")
    try:
        return Fernet(key.encode("ascii"))
    except (ValueError, TypeError, UnicodeEncodeError) as exc:
        raise ImproperlyConfigured("DOITNOW_BACKUP_ENCRYPTION_KEY is not a valid Fernet key.") from exc


def encrypt_backup(data):
    return _backup_fernet().encrypt(data)


def decrypt_backup(data):
    try:
        return _backup_fernet().decrypt(data)
    except (InvalidToken, ValueError, UnicodeEncodeError) as exc:
        raise ImproperlyConfigured("Backup decryption failed. Check the backup encryption key and file integrity.") from exc
