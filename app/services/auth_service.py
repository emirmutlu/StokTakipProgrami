from app.database.database import Database
from app.utils.security import hash_password, verify_password


class AuthService:
    """Tek kullanıcıya ait giriş ve hesap değiştirme işlemleri."""

    @staticmethod
    def authenticate(
        username: str,
        password: str,
    ) -> bool:
        """Kullanıcı adı ve şifreyi doğrular."""

        username = username.strip()

        if not username or not password:
            return False

        with Database.connection() as connection:
            user = connection.execute(
                """
                SELECT
                    username,
                    password_hash,
                    password_salt
                FROM app_user
                WHERE id = 1
                  AND username = ? COLLATE NOCASE
                """,
                (username,),
            ).fetchone()

        if user is None:
            return False

        return verify_password(
            password=password,
            stored_hash=user["password_hash"],
            stored_salt=user["password_salt"],
        )

    @staticmethod
    def get_username() -> str:
        """Kayıtlı tek kullanıcının kullanıcı adını döndürür."""

        with Database.connection() as connection:
            user = connection.execute(
                """
                SELECT username
                FROM app_user
                WHERE id = 1
                """
            ).fetchone()

        if user is None:
            return ""

        return str(user["username"])

    @staticmethod
    def change_credentials(
        current_password: str,
        new_username: str,
        new_password: str,
    ) -> tuple[bool, str]:
        """
        Tek kullanıcının kullanıcı adını ve şifresini değiştirir.

        Yeni şifre boş bırakılırsa mevcut şifre korunur.
        """

        new_username = new_username.strip()

        if not current_password:
            return False, "Mevcut şifre boş bırakılamaz."

        if len(new_username) < 3:
            return False, "Kullanıcı adı en az 3 karakter olmalıdır."

        if new_password and len(new_password) < 6:
            return False, "Yeni şifre en az 6 karakter olmalıdır."

        with Database.transaction() as connection:
            user = connection.execute(
                """
                SELECT
                    username,
                    password_hash,
                    password_salt
                FROM app_user
                WHERE id = 1
                """
            ).fetchone()

            if user is None:
                return False, "Kullanıcı hesabı bulunamadı."

            password_correct = verify_password(
                password=current_password,
                stored_hash=user["password_hash"],
                stored_salt=user["password_salt"],
            )

            if not password_correct:
                return False, "Mevcut şifre yanlış."

            username_changed = new_username != str(user["username"])
            password_changed = bool(new_password)

            if not username_changed and not password_changed:
                return False, "Değiştirilecek yeni bir bilgi bulunamadı."

            if password_changed:
                new_hash, new_salt = hash_password(new_password)
            else:
                new_hash = str(user["password_hash"])
                new_salt = str(user["password_salt"])

            connection.execute(
                """
                UPDATE app_user
                SET
                    username = ?,
                    password_hash = ?,
                    password_salt = ?,
                    updated_at = datetime('now', 'localtime')
                WHERE id = 1
                """,
                (
                    new_username,
                    new_hash,
                    new_salt,
                ),
            )

        return True, "Kullanıcı bilgileri başarıyla değiştirildi."