from app.database.database import Database


class SettingsService:
    """Program ayarlarını veritabanından okur ve günceller."""

    @staticmethod
    def get_value(
        setting_key: str,
        default_value: str = "",
    ) -> str:
        """Belirtilen ayarın metin değerini döndürür."""

        with Database.connection() as connection:
            setting = connection.execute(
                """
                SELECT setting_value
                FROM settings
                WHERE setting_key = ?
                """,
                (setting_key,),
            ).fetchone()

        if setting is None:
            return default_value

        return str(setting["setting_value"])

    @classmethod
    def get_boolean(
        cls,
        setting_key: str,
        default_value: bool = False,
    ) -> bool:
        """Belirtilen ayarın Boolean değerini döndürür."""

        default_text = "1" if default_value else "0"

        value = cls.get_value(
            setting_key=setting_key,
            default_value=default_text,
        )

        return value.strip().lower() in {
            "1",
            "true",
            "yes",
            "evet",
            "on",
        }

    @staticmethod
    def set_value(
        setting_key: str,
        setting_value: str,
    ) -> None:
        """Bir program ayarını oluşturur veya günceller."""

        with Database.transaction() as connection:
            connection.execute(
                """
                INSERT INTO settings (
                    setting_key,
                    setting_value
                )
                VALUES (?, ?)
                ON CONFLICT(setting_key)
                DO UPDATE SET
                    setting_value = excluded.setting_value
                """,
                (
                    setting_key,
                    setting_value,
                ),
            )

    @classmethod
    def set_boolean(
        cls,
        setting_key: str,
        setting_value: bool,
    ) -> None:
        """Boolean ayarı 1 veya 0 olarak kaydeder."""

        cls.set_value(
            setting_key=setting_key,
            setting_value=(
                "1"
                if setting_value
                else "0"
            ),
        )