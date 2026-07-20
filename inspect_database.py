import sqlite3

from app.utils.paths import DATABASE_PATH


def print_rows(
    title: str,
    rows: list[sqlite3.Row],
) -> None:
    """Veritabanı kayıtlarını terminalde gösterir."""

    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)

    if not rows:
        print("Kayıt bulunamadı.")
        return

    for row_number, row in enumerate(rows, start=1):
        print(f"\nKayıt {row_number}")

        for column_name in row.keys():
            print(f"  {column_name}: {row[column_name]}")


def main() -> None:
    """Program veritabanındaki temel tabloları gösterir."""

    if not DATABASE_PATH.exists():
        print(f"Veritabanı bulunamadı: {DATABASE_PATH}")
        return

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        products = connection.execute(
            """
            SELECT *
            FROM products
            ORDER BY id
            """
        ).fetchall()

        personnel = connection.execute(
            """
            SELECT *
            FROM personnel
            ORDER BY full_name COLLATE NOCASE
            """
        ).fetchall()

        movements = connection.execute(
            """
            SELECT
                stock_movements.*,
                products.name AS product_name
            FROM stock_movements
            INNER JOIN products
                ON products.id = stock_movements.product_id
            ORDER BY stock_movements.id
            """
        ).fetchall()

        users = connection.execute(
            """
            SELECT
                id,
                username,
                created_at,
                updated_at
            FROM app_user
            ORDER BY id
            """
        ).fetchall()

        settings = connection.execute(
            """
            SELECT *
            FROM settings
            ORDER BY setting_key
            """
        ).fetchall()

        print(f"Veritabanı yolu: {DATABASE_PATH}")

        print_rows(
            title="ÜRÜNLER",
            rows=list(products),
        )

        print_rows(
            title="PERSONELLER",
            rows=list(personnel),
        )

        print_rows(
            title="STOK HAREKETLERİ",
            rows=list(movements),
        )

        print_rows(
            title="KULLANICI",
            rows=list(users),
        )

        print_rows(
            title="AYARLAR",
            rows=list(settings),
        )

    finally:
        connection.close()


if __name__ == "__main__":
    main()