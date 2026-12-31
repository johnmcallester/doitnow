import os
import stat
import tempfile
from pathlib import Path
from unittest.mock import patch
from django.core.management import call_command, CommandError
from django.test import SimpleTestCase, override_settings
from core.backup_crypto import decrypt_backup, encrypt_backup

TEST_KEY="MDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDA="

@override_settings(DOITNOW_BACKUP_ENCRYPTION_KEY=TEST_KEY)
class EncryptedBackupTests(SimpleTestCase):
    def test_backup_encryption_round_trip(self):
        archive=b"mock postgres custom archive"
        encrypted=encrypt_backup(archive)
        self.assertNotIn(archive,encrypted)
        self.assertEqual(decrypt_backup(encrypted),archive)
    @patch("core.management.commands.backup_db.subprocess.run")
    def test_backup_command_writes_private_encrypted_file(self, run):
        run.return_value=type("Result",(),{"returncode":0,"stdout":b"custom archive bytes"})()
        with tempfile.TemporaryDirectory() as directory:
            destination=Path(directory)/"backup.enc"
            call_command("backup_db",str(destination))
            self.assertEqual(decrypt_backup(destination.read_bytes()),b"custom archive bytes")
            self.assertEqual(stat.S_IMODE(destination.stat().st_mode),0o600)
            args=run.call_args.args[0]
            self.assertIn("--format=custom",args)
            self.assertNotIn("ci-only-password",args)
    @patch("core.management.commands.restore_db.subprocess.run")
    def test_restore_requires_confirmation_and_decrypts_archive(self, run):
        with tempfile.TemporaryDirectory() as directory:
            backup=Path(directory)/"backup.enc"
            backup.write_bytes(encrypt_backup(b"custom archive bytes"))
            with self.assertRaises(CommandError): call_command("restore_db",str(backup))
            run.return_value=type("Result",(),{"returncode":0,"stderr":b""})()
            call_command("restore_db",str(backup),confirm=True)
            self.assertEqual(run.call_args.kwargs["input"],b"custom archive bytes")
            self.assertIn("--single-transaction",run.call_args.args[0])
