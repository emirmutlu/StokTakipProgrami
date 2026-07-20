import hashlib
import hmac
import os


PBKDF2_ITERATIONS = 600_000


def hash_password(
    password: str,
    salt: bytes | None = None,
) -> tuple[str, str]:
    """
    Parolayı PBKDF2-HMAC-SHA256 kullanarak hash'ler.

    Dönüş değeri:
        (password_hash, salt)
    """

    if not password:
        raise ValueError("Şifre boş olamaz.")

    if salt is None:
        salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        hash_name="sha256",
        password=password.encode("utf-8"),
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )

    return password_hash.hex(), salt.hex()


def verify_password(
    password: str,
    stored_hash: str,
    stored_salt: str,
) -> bool:
    """Girilen parolanın kayıtlı parola ile aynı olup olmadığını kontrol eder."""

    try:
        salt = bytes.fromhex(stored_salt)

        calculated_hash, _ = hash_password(
            password=password,
            salt=salt,
        )

        return hmac.compare_digest(
            calculated_hash,
            stored_hash,
        )

    except (TypeError, ValueError):
        return False