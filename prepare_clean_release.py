import shutil
from datetime import datetime
from pathlib import Path

from app.database.database import Database
from app.utils.paths import (
    APP_ROOT,
    BACKUPS_DIR,
    DATABASE_PATH,
    EXCEL_REPORTS_DIR,
    PDF_REPORTS_DIR,
    PRODUCT_IMAGES_DIR,
    ensure_app_directories,
)


DEVELOPER_ARCHIVES_DIR = APP_ROOT / "developer_archives"


def copy_directory_if_not_empty(
    source_directory: Path,
    destination_directory: Path,
) -> None:
    """İçinde dosya bulunan klasörü geliştirici arşivine kopyalar."""

    if not source_directory.exists():
        return

    source_items = list(source_directory.iterdir())

    if not source_items:
        return

    shutil.copytree(
        source_directory,
        destination_directory,
        dirs_exist_ok=True,
    )


def clear_directory(directory: Path) -> None:
    """Klasörün kendisini koruyarak içindeki bütün dosyaları siler."""

    directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    for item in directory.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()


def create_developer_archive() -> Path:
    """Temizlemeden önce mevcut test verilerini arşivler."""

    timestamp = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    archive_directory = (
        DEVELOPER_ARCHIVES_DIR
        / f"temizleme_oncesi_{timestamp}"
    )

    archive_directory.mkdir(
        parents=True,
        exist_ok=False,
    )

    if DATABASE_PATH.exists():
        database_archive_directory = (
            archive_directory / "data"
        )

        database_archive_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(
            DATABASE_PATH,
            database_archive_directory
            / DATABASE_PATH.name,
        )

    copy_directory_if_not_empty(
        source_directory=PRODUCT_IMAGES_DIR,
        destination_directory=(
            archive_directory
            / "images"
            / "products"
        ),
    )

    copy_directory_if_not_empty(
        source_directory=PDF_REPORTS_DIR,
        destination_directory=(
            archive_directory
            / "reports"
            / "pdf"
        ),
    )

    copy_directory_if_not_empty(
        source_directory=EXCEL_REPORTS_DIR,
        destination_directory=(
            archive_directory
            / "reports"
            / "excel"
        ),
    )

    copy_directory_if_not_empty(
        source_directory=BACKUPS_DIR,
        destination_directory=(
            archive_directory / "backups"
        ),
    )

    return archive_directory


def reset_application_data() -> None:
    """Bütün test verilerini silerek temiz teslim verisi oluşturur."""

    ensure_app_directories()

    archive_directory = create_developer_archive()

    if DATABASE_PATH.exists():
        DATABASE_PATH.unlink()

    clear_directory(PRODUCT_IMAGES_DIR)
    clear_directory(PDF_REPORTS_DIR)
    clear_directory(EXCEL_REPORTS_DIR)
    clear_directory(BACKUPS_DIR)

    # Veritabanı silindikten sonra boş tabloları ve
    # admin / 123456 kullanıcısını yeniden oluşturur.
    Database.initialize()

    print()
    print("=" * 72)
    print("TEMİZ TESLİM VERİSİ HAZIRLANDI")
    print("=" * 72)
    print(f"Yeni veritabanı: {DATABASE_PATH}")
    print(f"Eski test verileri arşivi: {archive_directory}")
    print()
    print("Varsayılan giriş bilgileri:")
    print("Kullanıcı adı: admin")
    print("Şifre: 123456")
    print()
    print("Ürünler, personeller, stok hareketleri, ürün görselleri ve raporlar")
    print("ile yedekler temizlendi.")
    print("=" * 72)


def main() -> None:
    """Kullanıcı onayından sonra temizleme işlemini başlatır."""

    print("=" * 72)
    print("TEMİZ TESLİM HAZIRLAMA ARACI")
    print("=" * 72)
    print()
    print("Bu işlem aşağıdaki test verilerini temizleyecektir:")
    print("- Ürünler")
    print("- Personeller")
    print("- Stok miktarları")
    print("- Stok hareketleri ve loglar")
    print("- Silinmiş ürün kayıtları")
    print("- Kullanıcı adı ve şifre değişiklikleri")
    print("- Ürün görselleri")
    print("- PDF ve Excel raporları")
    print("- Yedek dosyaları")
    print()
    print("Temizlemeden önce mevcut veriler developer_archives")
    print("klasörüne kopyalanacaktır.")
    print()
    print("ÖNEMLİ: Stok Takip Programı tamamen kapalı olmalıdır.")
    print()

    confirmation = input(
        "Devam etmek için TEMIZLE yazın: "
    ).strip()

    if confirmation != "TEMIZLE":
        print()
        print("İşlem iptal edildi. Hiçbir veri değiştirilmedi.")
        return

    try:
        reset_application_data()

    except PermissionError:
        print()
        print("Temizleme yapılamadı.")
        print(
            "Veritabanı veya başka bir dosya kullanımda. "
            "Stok Takip Programını tamamen kapatıp tekrar deneyin."
        )

    except Exception as error:
        print()
        print("Temizleme sırasında beklenmeyen bir hata oluştu.")
        print(f"Hata: {error}")


if __name__ == "__main__":
    main()