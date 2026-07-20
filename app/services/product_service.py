import sqlite3
import uuid
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.database.database import Database
from app.utils.paths import APP_ROOT, PRODUCT_IMAGES_DIR


class ProductService:
    """Ürün oluşturma, listeleme, düzenleme ve silme işlemleri."""

    @staticmethod
    def list_products(search_text: str = "") -> list[sqlite3.Row]:
        """Aktif ürünleri listeler."""

        search_text = search_text.strip()

        with Database.connection() as connection:
            if search_text:
                products = connection.execute(
                    """
                    SELECT
                        id,
                        name,
                        description,
                        image_path,
                        good_quantity,
                        defective_quantity,
                        good_quantity + defective_quantity AS total_quantity,
                        created_at,
                        updated_at
                    FROM products
                    WHERE is_active = 1
                      AND (
                          name LIKE ?
                          OR description LIKE ?
                      )
                    ORDER BY name COLLATE NOCASE
                    """,
                    (
                        f"%{search_text}%",
                        f"%{search_text}%",
                    ),
                ).fetchall()

            else:
                products = connection.execute(
                    """
                    SELECT
                        id,
                        name,
                        description,
                        image_path,
                        good_quantity,
                        defective_quantity,
                        good_quantity + defective_quantity AS total_quantity,
                        created_at,
                        updated_at
                    FROM products
                    WHERE is_active = 1
                    ORDER BY name COLLATE NOCASE
                    """
                ).fetchall()

        return list(products)

    @staticmethod
    def get_product(product_id: int) -> sqlite3.Row | None:
        """Kimliğine göre aktif ürünü getirir."""

        with Database.connection() as connection:
            product = connection.execute(
                """
                SELECT
                    id,
                    name,
                    description,
                    image_path,
                    good_quantity,
                    defective_quantity,
                    created_at,
                    updated_at
                FROM products
                WHERE id = ?
                  AND is_active = 1
                """,
                (product_id,),
            ).fetchone()

        return product

    @classmethod
    def create_product(
        cls,
        name: str,
        description: str,
        good_quantity: int,
        defective_quantity: int,
        image_source_path: str | None = None,
    ) -> tuple[bool, str]:
        """Yeni ürün oluşturur ve ilk stok hareketlerini kaydeder."""

        name = name.strip()
        description = description.strip()

        validation_message = cls._validate_product(
            name=name,
            good_quantity=good_quantity,
            defective_quantity=defective_quantity,
        )

        if validation_message:
            return False, validation_message

        saved_image_path: str | None = None

        try:
            if image_source_path:
                saved_image_path = cls._save_product_image(
                    image_source_path
                )

            with Database.transaction() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO products (
                        name,
                        description,
                        image_path,
                        good_quantity,
                        defective_quantity
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        name,
                        description,
                        saved_image_path,
                        good_quantity,
                        defective_quantity,
                    ),
                )

                product_id = int(cursor.lastrowid)

                if good_quantity > 0:
                    connection.execute(
                        """
                        INSERT INTO stock_movements (
                            product_id,
                            movement_type,
                            quantity,
                            good_quantity_before,
                            good_quantity_after,
                            defective_quantity_before,
                            defective_quantity_after,
                            person_name,
                            description
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            product_id,
                            "STOCK_IN_GOOD",
                            good_quantity,
                            0,
                            good_quantity,
                            0,
                            0,
                            "",
                            "Ürün oluşturulurken eklenen ilk sağlam stok.",
                        ),
                    )

                if defective_quantity > 0:
                    connection.execute(
                        """
                        INSERT INTO stock_movements (
                            product_id,
                            movement_type,
                            quantity,
                            good_quantity_before,
                            good_quantity_after,
                            defective_quantity_before,
                            defective_quantity_after,
                            person_name,
                            description
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            product_id,
                            "STOCK_IN_DEFECTIVE",
                            defective_quantity,
                            good_quantity,
                            good_quantity,
                            0,
                            defective_quantity,
                            "",
                            "Ürün oluşturulurken eklenen ilk arızalı stok.",
                        ),
                    )

            return True, "Ürün başarıyla oluşturuldu."

        except sqlite3.IntegrityError:
            cls._delete_image(saved_image_path)

            return False, (
                "Bu ürün adı daha önce kullanılmış. "
                "Farklı bir ürün adı yazın."
            )

        except (OSError, ValueError, UnidentifiedImageError) as error:
            cls._delete_image(saved_image_path)
            return False, f"Ürün görseli kaydedilemedi: {error}"

        except Exception:
            cls._delete_image(saved_image_path)
            raise

    @classmethod
    def update_product(
        cls,
        product_id: int,
        name: str,
        description: str,
        new_image_source_path: str | None = None,
        remove_current_image: bool = False,
    ) -> tuple[bool, str]:
        """
        Ürünün adını, açıklamasını ve görselini günceller.

        Stok miktarları bu ekrandan değiştirilmez.
        """

        name = name.strip()
        description = description.strip()

        if not name:
            return False, "Ürün adı boş bırakılamaz."

        current_product = cls.get_product(product_id)

        if current_product is None:
            return False, "Düzenlenecek ürün bulunamadı."

        old_image_path = current_product["image_path"]
        new_saved_image_path: str | None = None

        try:
            if new_image_source_path:
                new_saved_image_path = cls._save_product_image(
                    new_image_source_path
                )
                final_image_path = new_saved_image_path

            elif remove_current_image:
                final_image_path = None

            else:
                final_image_path = old_image_path

            with Database.transaction() as connection:
                connection.execute(
                    """
                    UPDATE products
                    SET
                        name = ?,
                        description = ?,
                        image_path = ?,
                        updated_at = datetime('now', 'localtime')
                    WHERE id = ?
                      AND is_active = 1
                    """,
                    (
                        name,
                        description,
                        final_image_path,
                        product_id,
                    ),
                )

            if old_image_path != final_image_path:
                cls._delete_image(old_image_path)

            return True, "Ürün bilgileri başarıyla güncellendi."

        except sqlite3.IntegrityError:
            cls._delete_image(new_saved_image_path)

            return False, (
                "Bu ürün adı başka bir üründe kullanılıyor. "
                "Farklı bir ürün adı yazın."
            )

        except (OSError, ValueError, UnidentifiedImageError) as error:
            cls._delete_image(new_saved_image_path)
            return False, f"Ürün görseli kaydedilemedi: {error}"

        except Exception:
            cls._delete_image(new_saved_image_path)
            raise

    @staticmethod
    def archive_product(product_id: int) -> tuple[bool, str]:
        """
        Ürünü aktif listeden kaldırır.

        Ürün kaydı ve stok hareketleri geçmiş kayıtların korunması
        amacıyla veritabanından fiziksel olarak silinmez.
        """

        with Database.transaction() as connection:
            product = connection.execute(
                """
                SELECT
                    id,
                    name
                FROM products
                WHERE id = ?
                  AND is_active = 1
                """,
                (product_id,),
            ).fetchone()

            if product is None:
                return False, "Silinecek ürün bulunamadı."

            archived_name = (
                f"{product['name']} [Silindi #{product_id}]"
            )

            connection.execute(
                """
                UPDATE products
                SET
                    name = ?,
                    is_active = 0,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?
                """,
                (
                    archived_name,
                    product_id,
                ),
            )

        return True, (
            "Ürün listeden kaldırıldı. "
            "Ürüne ait eski stok hareketleri ve loglar korunmaktadır."
        )

    @staticmethod
    def get_absolute_image_path(
        relative_image_path: str | None,
    ) -> Path | None:
        """Veritabanındaki göreli görsel yolunu tam yola çevirir."""

        if not relative_image_path:
            return None

        image_path = APP_ROOT / relative_image_path

        if not image_path.exists():
            return None

        return image_path

    @staticmethod
    def _validate_product(
        name: str,
        good_quantity: int,
        defective_quantity: int,
    ) -> str:
        """Ürün oluşturma alanlarını kontrol eder."""

        if not name:
            return "Ürün adı boş bırakılamaz."

        if good_quantity < 0:
            return "Sağlam ürün adedi negatif olamaz."

        if defective_quantity < 0:
            return "Arızalı ürün adedi negatif olamaz."

        return ""

    @staticmethod
    def _save_product_image(source_path: str) -> str:
        """Seçilen görseli ürün görselleri klasörüne kaydeder."""

        source = Path(source_path)

        if not source.exists():
            raise FileNotFoundError(
                "Seçilen görsel dosyası bulunamadı."
            )

        PRODUCT_IMAGES_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        file_name = f"{uuid.uuid4().hex}.jpg"
        destination = PRODUCT_IMAGES_DIR / file_name

        with Image.open(source) as opened_image:
            image = ImageOps.exif_transpose(opened_image)

            if (
                image.mode in ("RGBA", "LA")
                or "transparency" in image.info
            ):
                rgba_image = image.convert("RGBA")

                background = Image.new(
                    "RGB",
                    rgba_image.size,
                    "white",
                )

                background.paste(
                    rgba_image,
                    mask=rgba_image.getchannel("A"),
                )

                image = background

            else:
                image = image.convert("RGB")

            image.thumbnail(
                (1200, 1200),
                Image.Resampling.LANCZOS,
            )

            image.save(
                destination,
                format="JPEG",
                quality=90,
                optimize=True,
            )

        return destination.relative_to(APP_ROOT).as_posix()

    @staticmethod
    def _delete_image(relative_image_path: str | None) -> None:
        """Programa ait ürün görselini güvenli şekilde siler."""

        if not relative_image_path:
            return

        try:
            image_path = (
                APP_ROOT / relative_image_path
            ).resolve()

            product_directory = PRODUCT_IMAGES_DIR.resolve()

            if image_path.parent != product_directory:
                return

            if image_path.exists():
                image_path.unlink()

        except OSError:
            pass