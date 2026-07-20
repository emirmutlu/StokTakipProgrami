import sqlite3

from app.database.database import Database


class PersonnelService:
    """Personel ekleme, listeleme, düzenleme ve pasife alma işlemleri."""

    @staticmethod
    def list_personnel(search_text: str = "") -> list[sqlite3.Row]:
        """Aktif personelleri ada göre listeler."""

        search_text = search_text.strip()

        with Database.connection() as connection:
            if search_text:
                rows = connection.execute(
                    """
                    SELECT
                        id,
                        full_name,
                        is_active,
                        created_at,
                        updated_at
                    FROM personnel
                    WHERE is_active = 1
                      AND full_name LIKE ?
                    ORDER BY full_name COLLATE NOCASE
                    """,
                    (f"%{search_text}%",),
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT
                        id,
                        full_name,
                        is_active,
                        created_at,
                        updated_at
                    FROM personnel
                    WHERE is_active = 1
                    ORDER BY full_name COLLATE NOCASE
                    """
                ).fetchall()

        return list(rows)

    @staticmethod
    def list_active_personnel() -> list[sqlite3.Row]:
        """Stok işlemi ekranında kullanılacak aktif personelleri getirir."""

        return PersonnelService.list_personnel()

    @staticmethod
    def get_personnel(personnel_id: int) -> sqlite3.Row | None:
        """Kimliğine göre aktif personeli getirir."""

        with Database.connection() as connection:
            row = connection.execute(
                """
                SELECT
                    id,
                    full_name,
                    is_active,
                    created_at,
                    updated_at
                FROM personnel
                WHERE id = ?
                  AND is_active = 1
                """,
                (personnel_id,),
            ).fetchone()

        return row

    @classmethod
    def create_personnel(cls, full_name: str) -> tuple[bool, str]:
        """Yeni personel oluşturur."""

        full_name = cls._normalize_name(full_name)
        validation_message = cls._validate_name(full_name)

        if validation_message:
            return False, validation_message

        with Database.transaction() as connection:
            duplicate = connection.execute(
                """
                SELECT id
                FROM personnel
                WHERE full_name = ? COLLATE NOCASE
                  AND is_active = 1
                LIMIT 1
                """,
                (full_name,),
            ).fetchone()

            if duplicate is not None:
                return False, "Bu ad ve soyad ile aktif bir personel zaten var."

            connection.execute(
                """
                INSERT INTO personnel (full_name)
                VALUES (?)
                """,
                (full_name,),
            )

        return True, "Personel başarıyla eklendi."

    @classmethod
    def update_personnel(
        cls,
        personnel_id: int,
        full_name: str,
    ) -> tuple[bool, str]:
        """Personelin ad ve soyad bilgisini günceller."""

        full_name = cls._normalize_name(full_name)
        validation_message = cls._validate_name(full_name)

        if validation_message:
            return False, validation_message

        with Database.transaction() as connection:
            current = connection.execute(
                """
                SELECT id
                FROM personnel
                WHERE id = ?
                  AND is_active = 1
                """,
                (personnel_id,),
            ).fetchone()

            if current is None:
                return False, "Düzenlenecek personel bulunamadı."

            duplicate = connection.execute(
                """
                SELECT id
                FROM personnel
                WHERE full_name = ? COLLATE NOCASE
                  AND is_active = 1
                  AND id <> ?
                LIMIT 1
                """,
                (full_name, personnel_id),
            ).fetchone()

            if duplicate is not None:
                return False, "Bu ad ve soyad ile aktif bir personel zaten var."

            connection.execute(
                """
                UPDATE personnel
                SET
                    full_name = ?,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (full_name, personnel_id),
            )

        return True, "Personel bilgisi başarıyla güncellendi."

    @staticmethod
    def archive_personnel(personnel_id: int) -> tuple[bool, str]:
        """Personeli aktif listeden kaldırır, eski logları korur."""

        with Database.transaction() as connection:
            current = connection.execute(
                """
                SELECT id, full_name
                FROM personnel
                WHERE id = ?
                  AND is_active = 1
                """,
                (personnel_id,),
            ).fetchone()

            if current is None:
                return False, "Pasife alınacak personel bulunamadı."

            connection.execute(
                """
                UPDATE personnel
                SET
                    is_active = 0,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (personnel_id,),
            )

        return True, (
            "Personel aktif listeden kaldırıldı. "
            "Geçmiş stok hareketleri ve rapor kayıtları korunmaktadır."
        )

    @staticmethod
    def _normalize_name(full_name: str) -> str:
        """Fazla boşlukları temizleyerek ad soyadı düzenler."""

        return " ".join(full_name.strip().split())

    @staticmethod
    def _validate_name(full_name: str) -> str:
        """Ad soyad alanını doğrular."""

        if not full_name:
            return "Ad soyad alanı boş bırakılamaz."

        if len(full_name) < 3:
            return "Ad soyad en az 3 karakter olmalıdır."

        if len(full_name) > 120:
            return "Ad soyad en fazla 120 karakter olabilir."

        if len(full_name.split()) < 2:
            return "Lütfen personelin adını ve soyadını birlikte yazın."

        return ""
