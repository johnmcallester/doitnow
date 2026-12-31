import os
import subprocess
from pathlib import Path
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management.base import BaseCommand, CommandError
from core.backup_crypto import decrypt_backup

class Command(BaseCommand):
    help = "Restore PostgreSQL from an encrypted custom-format backup."
    def add_arguments(self, parser):
        parser.add_argument("backup", help="Path to the encrypted backup file.")
        parser.add_argument("--confirm", action="store_true", help="Required confirmation; restore replaces matching database objects.")
    def handle(self, *args, **options):
        if not options["confirm"]:
            raise CommandError("Restore is destructive. Re-run with --confirm after verifying the target database.")
        database = settings.DATABASES["default"]
        if database["ENGINE"] != "django.db.backends.postgresql":
            raise CommandError("Restore currently supports PostgreSQL only.")
        try:
            encrypted = Path(options["backup"]).expanduser().read_bytes()
            archive = decrypt_backup(encrypted)
        except OSError as exc:
            raise CommandError("Backup file could not be read.") from exc
        except ImproperlyConfigured as exc:
            raise CommandError(str(exc)) from exc
        env = os.environ.copy()
        env["PGPASSWORD"] = database.get("PASSWORD", "")
        command = ["pg_restore", "--host", database.get("HOST") or "127.0.0.1", "--port", str(database.get("PORT") or 5432), "--username", database["USER"], "--dbname", database["NAME"], "--clean", "--if-exists", "--no-owner", "--no-acl", "--exit-on-error", "--single-transaction"]
        try:
            result = subprocess.run(command, input=archive, capture_output=True, env=env, check=False)
        except OSError as exc:
            raise CommandError("pg_restore could not be executed. Install PostgreSQL client tools.") from exc
        if result.returncode:
            raise CommandError("pg_restore failed. The target database may be incompatible or the application role may lack restore privileges.")
        self.stdout.write(self.style.SUCCESS("Encrypted backup restored successfully."))
