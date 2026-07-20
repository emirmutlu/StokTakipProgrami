from pathlib import Path
import sys


def get_app_root() -> Path:
    """
    Uygulamanın ana klasörünü döndürür.

    PyCharm üzerinden çalışırken proje klasörünü,
    EXE olarak çalışırken EXE'nin bulunduğu klasörü kullanır.
    """

    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parents[2]


APP_ROOT = get_app_root()

DATA_DIR = APP_ROOT / "data"
IMAGES_DIR = APP_ROOT / "images"
PRODUCT_IMAGES_DIR = IMAGES_DIR / "products"

REPORTS_DIR = APP_ROOT / "reports"
PDF_REPORTS_DIR = REPORTS_DIR / "pdf"
EXCEL_REPORTS_DIR = REPORTS_DIR / "excel"

BACKUPS_DIR = APP_ROOT / "backups"
ASSETS_DIR = APP_ROOT / "assets"
DEFAULT_ASSETS_DIR = ASSETS_DIR / "default"
ICONS_DIR = ASSETS_DIR / "icons"

DATABASE_PATH = DATA_DIR / "stock_tracker.db"


def ensure_app_directories() -> None:
    """Programın ihtiyaç duyduğu klasörleri oluşturur."""

    directories = [
        DATA_DIR,
        IMAGES_DIR,
        PRODUCT_IMAGES_DIR,
        REPORTS_DIR,
        PDF_REPORTS_DIR,
        EXCEL_REPORTS_DIR,
        BACKUPS_DIR,
        ASSETS_DIR,
        DEFAULT_ASSETS_DIR,
        ICONS_DIR,
    ]

    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)