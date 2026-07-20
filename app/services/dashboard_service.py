from app.database.database import Database


class DashboardService:
    """Dashboard üzerindeki özet stok bilgilerini hazırlar."""

    @staticmethod
    def get_summary() -> dict[str, int]:
        """Ürün ve stok özetlerini döndürür."""

        with Database.connection() as connection:
            product_summary = connection.execute(
                """
                SELECT
                    COUNT(*) AS product_count,
                    COALESCE(SUM(good_quantity), 0) AS good_quantity,
                    COALESCE(SUM(defective_quantity), 0) AS defective_quantity
                FROM products
                WHERE is_active = 1
                """
            ).fetchone()

            today_summary = connection.execute(
                """
                SELECT COUNT(*) AS movement_count
                FROM stock_movements
                WHERE date(created_at) = date('now', 'localtime')
                """
            ).fetchone()

        return {
            "product_count": int(product_summary["product_count"]),
            "good_quantity": int(product_summary["good_quantity"]),
            "defective_quantity": int(
                product_summary["defective_quantity"]
            ),
            "today_movement_count": int(
                today_summary["movement_count"]
            ),
        }