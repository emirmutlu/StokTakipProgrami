import sqlite3
from datetime import datetime
from pathlib import Path

from app.database.database import Database
from app.utils.paths import (
    BACKUPS_DIR,
    DATABASE_PATH,
    ensure_app_directories,
)


class BackupService:
    """Veritabanı yedekleme ve geri yükleme işlemlerini yönetir."""

    REQUIRED_TABLES = {
        "app_user",
        "products",
        "stock_movements",
        "settings",
    }

    MAX_BACKUP_COUNT = 30

    @classmethod
    def create_backup(
        cls,
        prefix: str = "stok_yedek",
    ) -> Path:
        """SQLite veritabanının güvenli bir yedeğini oluşturur."""

        ensure_app_directories()

        if not DATABASE_PATH.exists():
            raise FileNotFoundError(
                "Yedeklenecek veritabanı dosyası bulunamadı."
            )

        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        backup_path = (
            BACKUPS_DIR
            / f"{prefix}_{timestamp}.db"
        )

        source_connection = Database.connect()
        destination_connection = sqlite3.connect(
            backup_path
        )

        try:
            source_connection.backup(
                destination_connection
            )

            destination_connection.commit()

        except Exception:
            destination_connection.close()
            source_connection.close()

            if backup_path.exists():
                try:
                    backup_path.unlink()
                except OSError:
                    pass

            raise

        finally:
            try:
                destination_connection.close()
            except Exception:
                pass

            try:
                source_connection.close()
            except Exception:
                pass

        valid, validation_message = cls.validate_backup(
            backup_path
        )

        if not valid:
            try:
                backup_path.unlink()
            except OSError:
                pass

            raise RuntimeError(validation_message)

        cls.cleanup_old_backups()

        return backup_path

    @classmethod
    def validate_backup(
        cls,
        backup_path: str | Path,
    ) -> tuple[bool, str]:
        """Seçilen dosyanın geçerli bir stok veritabanı olup olmadığını kontrol eder."""

        path = Path(backup_path)

        if not path.exists():
            return False, "Seçilen yedek dosyası bulunamadı."

        if not path.is_file():
            return False, "Seçilen yol geçerli bir dosya değil."

        try:
            connection = sqlite3.connect(
                f"file:{path.resolve().as_posix()}?mode=ro",
                uri=True,
            )

        except sqlite3.Error as error:
            return False, (
                "Yedek veritabanı açılamadı.\n"
                f"Hata: {error}"
            )

        try:
            integrity_result = connection.execute(
                "PRAGMA quick_check"
            ).fetchone()

            if (
                integrity_result is None
                or str(integrity_result[0]).lower() != "ok"
            ):
                return False, (
                    "Seçilen veritabanı dosyasının bütünlük "
                    "kontrolü başarısız oldu."
                )

            table_rows = connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            ).fetchall()

            table_names = {
                str(row[0])
                for row in table_rows
            }

            missing_tables = (
                cls.REQUIRED_TABLES
                - table_names
            )

            if missing_tables:
                missing_text = ", ".join(
                    sorted(missing_tables)
                )

                return False, (
                    "Seçilen dosya geçerli bir stok takip "
                    "veritabanı değil.\n\n"
                    f"Eksik tablolar: {missing_text}"
                )

            return True, "Yedek dosyası geçerli."

        except sqlite3.Error as error:
            return False, (
                "Yedek veritabanı kontrol edilemedi.\n"
                f"Hata: {error}"
            )

        finally:
            connection.close()

    @classmethod
    def restore_backup(
        cls,
        backup_path: str | Path,
    ) -> tuple[Path, Path]:
        """
        Seçilen yedeği aktif veritabanına geri yükler.

        Geri yükleme başlamadan önce mevcut veritabanının
        güvenlik yedeği oluşturulur.

        Dönüş:
            (geri yüklenen dosya, güvenlik yedeği)
        """

        source_path = Path(backup_path).resolve()

        if source_path == DATABASE_PATH.resolve():
            raise ValueError(
                "Aktif veritabanı dosyası yedek olarak seçilemez."
            )

        valid, validation_message = cls.validate_backup(
            source_path
        )

        if not valid:
            raise ValueError(validation_message)

        safety_backup = cls.create_backup(
            prefix="geri_yukleme_oncesi"
        )

        source_connection = sqlite3.connect(
            source_path
        )

        destination_connection = Database.connect()

        try:
            destination_connection.execute(
                "PRAGMA foreign_keys = OFF"
            )

            source_connection.backup(
                destination_connection
            )

            destination_connection.commit()

            destination_connection.execute(
                "PRAGMA foreign_keys = ON"
            )

            integrity_result = destination_connection.execute(
                "PRAGMA quick_check"
            ).fetchone()

            if (
                integrity_result is None
                or str(integrity_result[0]).lower() != "ok"
            ):
                raise RuntimeError(
                    "Geri yüklenen veritabanının bütünlük "
                    "kontrolü başarısız oldu."
                )

        except Exception:
            destination_connection.rollback()

            cls._restore_safety_backup(
                safety_backup
            )

            raise

        finally:
            source_connection.close()
            destination_connection.close()

        # Eski sürüm yedekleri geri yüklendiğinde yeni tablolar ve
        # sütunlar otomatik olarak eklenir.
        Database.initialize()

        return source_path, safety_backup

    @classmethod
    def _restore_safety_backup(
        cls,
        safety_backup: Path,
    ) -> None:
        """Başarısız geri yükleme sonrasında güvenlik yedeğini geri yükler."""

        source_connection = sqlite3.connect(
            safety_backup
        )

        destination_connection = Database.connect()

        try:
            destination_connection.execute(
                "PRAGMA foreign_keys = OFF"
            )

            source_connection.backup(
                destination_connection
            )

            destination_connection.commit()

            destination_connection.execute(
                "PRAGMA foreign_keys = ON"
            )

        finally:
            source_connection.close()
            destination_connection.close()

    @classmethod
    def cleanup_old_backups(cls) -> None:
        """En yeni belirli sayıdaki yedeği saklar."""

        BACKUPS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        backup_files = sorted(
            BACKUPS_DIR.glob("*.db"),
            key=lambda path: path.stat().st_mtime,
            reverse=True,
        )

        old_backups = backup_files[
            cls.MAX_BACKUP_COUNT:
        ]

        for backup_path in old_backups:
            try:
                backup_path.unlink()
            except OSError:
                pass