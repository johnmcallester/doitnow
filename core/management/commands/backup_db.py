import os
import subprocess
from pathlib import Path
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand, CommandError
from core.backup_crypto import encrypt_backup

class Command(BaseCommand):
    help = "Create an encrypted PostgreSQL custom-format backup."
    def add_arguments(self, parser):
        parser.add_argument("output", help="Destination path for the encrypted backup file.")
    def handle(self, *args, **options):
        database = settings.DATABASES["default"]
        if database["ENGINE"] != "django.db.backends.postgresql":
            raise CommandError("Encrypted backup currently supports PostgreSQL only.")
        env = os.environ.copy()
        env["PGPASSWORD"] = database.get("PASSWORD", "")
        command = ["pg_dump", "--host", database.get("HOST") or "127.0.0.1", "--port", str(database.get("PORT") or 5432), "--username", database["USER"], "--dbname", database["NAME"], "--format=custom", "--no-owner", "--no-acl", "--file=-"]
        try:
            result = subprocess.run(command, capture_output=True, env=env, check=False)
        except OSError as exc:
            raise CommandError("pg_dump could not be executed. Install PostgreSQL client tools.") from exc
        if result.returncode:
            raise CommandError("pg_dump failed. Check PostgreSQL connectivity and application-role permissions.")
        try:
            encrypted = encrypt_backup(result.stdout)
        except ImproperlyConfigured as exc:
            raise CommandError(str(exc)) from exc
        destination = Path(options["output"]).expanduser().resolve()
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(encrypted)
        except FileExistsError as exc:
            raise CommandError("Destination already exists. Choose a new backup filename; existing backups are never overwritten.") from exc
        self.stdout.write(self.style.SUCCESS(f"Encrypted database backup created: {destination}"))
