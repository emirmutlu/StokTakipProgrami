import sqlite3

from app.database.database import Database


class StockMovementService:
    """Stok giriş, çıkış ve arızalı ürün işlemlerini yönetir."""

    MOVEMENT_LABELS = {
        "INITIAL_STOCK": "İlk Stok",
        "STOCK_IN_GOOD": "Sağlam Stok Girişi",
        "STOCK_IN_DEFECTIVE": "Arızalı Stok Girişi",
        "STOCK_OUT_GOOD": "Sağlam Stok Çıkışı",
        "GOOD_TO_DEFECTIVE": "Sağlamdan Arızalıya Aktarma",
        "DEFECTIVE_TO_GOOD": "Arızalıdan Sağlama Döndürme",
        "DEFECTIVE_OUT": "Arızalı Ürünü Stoktan Çıkarma",
        "CORRECTION": "Stok Düzeltme",
    }

    @staticmethod
    def list_active_products() -> list[sqlite3.Row]:
        """Stok işlemi yapılabilecek aktif ürünleri listeler."""

        with Database.connection() as connection:
            products = connection.execute(
                """
                SELECT
                    id,
                    name,
                    good_quantity,
                    defective_quantity
                FROM products
                WHERE is_active = 1
                ORDER BY name COLLATE NOCASE
                """
            ).fetchall()

        return list(products)

    @staticmethod
    def get_product_stock(product_id: int) -> sqlite3.Row | None:
        """Ürünün mevcut sağlam ve arızalı stoklarını getirir."""

        with Database.connection() as connection:
            product = connection.execute(
                """
                SELECT
                    id,
                    name,
                    good_quantity,
                    defective_quantity
                FROM products
                WHERE id = ?
                  AND is_active = 1
                """,
                (product_id,),
            ).fetchone()

        return product

    @classmethod
    def create_movement(
        cls,
        product_id: int,
        movement_type: str,
        quantity: int,
        personnel_id: int,
        description: str,
    ) -> tuple[bool, str]:
        """Stok hareketini uygular ve seçilen personelle log kaydı oluşturur."""

        description = description.strip()

        allowed_types = {
            "STOCK_IN_GOOD",
            "STOCK_IN_DEFECTIVE",
            "STOCK_OUT_GOOD",
            "GOOD_TO_DEFECTIVE",
            "DEFECTIVE_TO_GOOD",
            "DEFECTIVE_OUT",
        }

        if movement_type not in allowed_types:
            return False, "Geçersiz stok hareketi seçildi."

        if quantity <= 0:
            return False, "İşlem miktarı sıfırdan büyük olmalıdır."

        if personnel_id <= 0:
            return False, "İşlemi yapan personel seçilmelidir."

        with Database.transaction() as connection:
            product = connection.execute(
                """
                SELECT
                    id,
                    name,
                    good_quantity,
                    defective_quantity
                FROM products
                WHERE id = ?
                  AND is_active = 1
                """,
                (product_id,),
            ).fetchone()

            if product is None:
                return False, "Stok işlemi yapılacak ürün bulunamadı."

            personnel = connection.execute(
                """
                SELECT id, full_name
                FROM personnel
                WHERE id = ?
                  AND is_active = 1
                """,
                (personnel_id,),
            ).fetchone()

            if personnel is None:
                return False, (
                    "Seçilen personel bulunamadı veya artık aktif değil. "
                    "Personel listesini yenileyip tekrar deneyin."
                )

            person_name = str(personnel["full_name"]).strip()

            good_before = int(product["good_quantity"])
            defective_before = int(product["defective_quantity"])

            good_after = good_before
            defective_after = defective_before

            if movement_type == "STOCK_IN_GOOD":
                good_after += quantity

            elif movement_type == "STOCK_IN_DEFECTIVE":
                defective_after += quantity

            elif movement_type == "STOCK_OUT_GOOD":
                if quantity > good_before:
                    return False, (
                        "Çıkış miktarı mevcut sağlam stoktan fazla olamaz.\n"
                        f"Mevcut sağlam stok: {good_before}"
                    )

                good_after -= quantity

            elif movement_type == "GOOD_TO_DEFECTIVE":
                if quantity > good_before:
                    return False, (
                        "Arızalıya aktarılacak miktar mevcut sağlam "
                        "stoktan fazla olamaz.\n"
                        f"Mevcut sağlam stok: {good_before}"
                    )

                good_after -= quantity
                defective_after += quantity

            elif movement_type == "DEFECTIVE_TO_GOOD":
                if quantity > defective_before:
                    return False, (
                        "Sağlama döndürülecek miktar mevcut arızalı "
                        "stoktan fazla olamaz.\n"
                        f"Mevcut arızalı stok: {defective_before}"
                    )

                defective_after -= quantity
                good_after += quantity

            elif movement_type == "DEFECTIVE_OUT":
                if quantity > defective_before:
                    return False, (
                        "Çıkarılacak miktar mevcut arızalı stoktan "
                        "fazla olamaz.\n"
                        f"Mevcut arızalı stok: {defective_before}"
                    )

                defective_after -= quantity

            connection.execute(
                """
                UPDATE products
                SET
                    good_quantity = ?,
                    defective_quantity = ?,
                    updated_at = datetime('now', 'localtime')
                WHERE id = ?
                  AND is_active = 1
                """,
                (
                    good_after,
                    defective_after,
                    product_id,
                ),
            )

            connection.execute(
                """
                INSERT INTO stock_movements (
                    product_id,
                    personnel_id,
                    movement_type,
                    quantity,
                    good_quantity_before,
                    good_quantity_after,
                    defective_quantity_before,
                    defective_quantity_after,
                    person_name,
                    description
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    product_id,
                    personnel_id,
                    movement_type,
                    quantity,
                    good_before,
                    good_after,
                    defective_before,
                    defective_after,
                    person_name,
                    description,
                ),
            )

        movement_label = cls.get_movement_label(movement_type)

        return True, (
            f"{movement_label} başarıyla kaydedildi.\n\n"
            f"İşlemi yapan personel: {person_name}\n"
            f"Yeni sağlam stok: {good_after}\n"
            f"Yeni arızalı stok: {defective_after}"
        )

    @staticmethod
    def list_movements(
        search_text: str = "",
    ) -> list[sqlite3.Row]:
        """Bütün stok hareketlerini en yeniden eskiye doğru listeler."""

        search_text = search_text.strip()

        with Database.connection() as connection:
            if search_text:
                search_value = f"%{search_text}%"

                movements = connection.execute(
                    """
                    SELECT
                        stock_movements.id,
                        stock_movements.product_id,
                        stock_movements.personnel_id,
                        stock_movements.movement_type,
                        stock_movements.quantity,
                        stock_movements.good_quantity_before,
                        stock_movements.good_quantity_after,
                        stock_movements.defective_quantity_before,
                        stock_movements.defective_quantity_after,
                        stock_movements.person_name,
                        stock_movements.description,
                        stock_movements.created_at,
                        products.name AS product_name
                    FROM stock_movements
                    INNER JOIN products
                        ON products.id = stock_movements.product_id
                    WHERE
                        products.name LIKE ?
                        OR stock_movements.person_name LIKE ?
                        OR stock_movements.description LIKE ?
                        OR stock_movements.movement_type LIKE ?
                    ORDER BY stock_movements.id DESC
                    """,
                    (
                        search_value,
                        search_value,
                        search_value,
                        search_value,
                    ),
                ).fetchall()

            else:
                movements = connection.execute(
                    """
                    SELECT
                        stock_movements.id,
                        stock_movements.product_id,
                        stock_movements.personnel_id,
                        stock_movements.movement_type,
                        stock_movements.quantity,
                        stock_movements.good_quantity_before,
                        stock_movements.good_quantity_after,
                        stock_movements.defective_quantity_before,
                        stock_movements.defective_quantity_after,
                        stock_movements.person_name,
                        stock_movements.description,
                        stock_movements.created_at,
                        products.name AS product_name
                    FROM stock_movements
                    INNER JOIN products
                        ON products.id = stock_movements.product_id
                    ORDER BY stock_movements.id DESC
                    """
                ).fetchall()

        return list(movements)

    @staticmethod
    def list_product_movements(
        product_id: int,
    ) -> list[sqlite3.Row]:
        """Yalnızca belirtilen ürüne ait stok hareketlerini listeler."""

        with Database.connection() as connection:
            movements = connection.execute(
                """
                SELECT
                    stock_movements.id,
                    stock_movements.product_id,
                    stock_movements.personnel_id,
                    stock_movements.movement_type,
                    stock_movements.quantity,
                    stock_movements.good_quantity_before,
                    stock_movements.good_quantity_after,
                    stock_movements.defective_quantity_before,
                    stock_movements.defective_quantity_after,
                    stock_movements.person_name,
                    stock_movements.description,
                    stock_movements.created_at,
                    products.name AS product_name
                FROM stock_movements
                INNER JOIN products
                    ON products.id = stock_movements.product_id
                WHERE stock_movements.product_id = ?
                ORDER BY stock_movements.id DESC
                """,
                (product_id,),
            ).fetchall()

        return list(movements)

    @classmethod
    def get_movement_label(cls, movement_type: str) -> str:
        """Hareket kodunu kullanıcıya gösterilecek metne çevirir."""

        return cls.MOVEMENT_LABELS.get(
            movement_type,
            movement_type,
        )
