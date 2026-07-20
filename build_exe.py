import shutil
import subprocess
import sys
from pathlib import Path


APP_NAME = "StokTakipProgrami"

PROJECT_ROOT = Path(__file__).resolve().parent
MAIN_FILE = PROJECT_ROOT / "main.py"

BUILD_DIR = PROJECT_ROOT / "build"
DIST_DIR = PROJECT_ROOT / "dist"

OUTPUT_DIR = DIST_DIR / APP_NAME

ASSETS_SOURCE_DIR = PROJECT_ROOT / "assets"
ICON_PATH = ASSETS_SOURCE_DIR / "icons" / "app.ico"


def remove_old_build_files() -> None:
    """Önceki PyInstaller çıktılarını temizler."""

    for directory in (
        BUILD_DIR,
        DIST_DIR,
    ):
        if directory.exists():
            shutil.rmtree(directory)

    spec_file = PROJECT_ROOT / f"{APP_NAME}.spec"

    if spec_file.exists():
        spec_file.unlink()


def create_pyinstaller_command() -> list[str]:
    """PyInstaller komutunu hazırlar."""

    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name",
        APP_NAME,
        "--collect-all",
        "customtkinter",
        "--collect-all",
        "reportlab",
        "--collect-all",
        "openpyxl",
    ]

    # assets/icons/app.ico mevcutsa uygulama simgesi olarak kullanılır.
    if ICON_PATH.exists():
        command.extend(
            [
                "--icon",
                str(ICON_PATH),
            ]
        )

    command.append(str(MAIN_FILE))

    return command


def copy_assets() -> None:
    """Assets klasörünü taşınabilir uygulama klasörüne kopyalar."""

    target_assets_directory = OUTPUT_DIR / "assets"

    if ASSETS_SOURCE_DIR.exists():
        shutil.copytree(
            ASSETS_SOURCE_DIR,
            target_assets_directory,
            dirs_exist_ok=True,
        )

    else:
        target_assets_directory.mkdir(
            parents=True,
            exist_ok=True,
        )


def create_portable_directories() -> None:
    """
    EXE yanında tutulacak yazılabilir veri klasörlerini oluşturur.

    Geliştirme sırasında kullanılan veritabanı, loglar, raporlar,
    görseller ve yedekler bu klasöre kopyalanmaz.
    """

    directories = [
        OUTPUT_DIR / "data",
        OUTPUT_DIR / "images",
        OUTPUT_DIR / "images" / "products",
        OUTPUT_DIR / "reports",
        OUTPUT_DIR / "reports" / "pdf",
        OUTPUT_DIR / "reports" / "excel",
        OUTPUT_DIR / "backups",
        OUTPUT_DIR / "assets",
        OUTPUT_DIR / "assets" / "default",
        OUTPUT_DIR / "assets" / "icons",
    ]

    for directory in directories:
        directory.mkdir(
            parents=True,
            exist_ok=True,
        )


def print_result() -> None:
    """Oluşturulan taşınabilir uygulama bilgilerini gösterir."""

    executable_path = OUTPUT_DIR / f"{APP_NAME}.exe"

    print()
    print("=" * 78)
    print("TAŞINABİLİR UYGULAMA BAŞARIYLA OLUŞTURULDU")
    print("=" * 78)
    print()
    print(f"Uygulama klasörü:\n{OUTPUT_DIR}")
    print()
    print(f"Çalıştırılacak EXE:\n{executable_path}")
    print()
    print("Bu klasörde geliştirme sırasında oluşturulan test ürünleri,")
    print("stok hareketleri, ürün görselleri, raporlar ve yedekler yoktur.")
    print()
    print("İlk giriş bilgileri:")
    print("Kullanıcı adı: admin")
    print("Şifre: 123456")
    print()
    print("ÖNEMLİ:")
    print("Sadece EXE dosyasını taşımayın.")
    print("StokTakipProgrami klasörünün tamamını kopyalayın.")
    print("=" * 78)


def main() -> None:
    """Taşınabilir Windows uygulama klasörünü oluşturur."""

    if not MAIN_FILE.exists():
        print(f"main.py bulunamadı: {MAIN_FILE}")
        return

    print("=" * 78)
    print("STOK TAKİP PROGRAMI EXE OLUŞTURMA")
    print("=" * 78)
    print()
    print("Eski build ve dist klasörleri temizleniyor...")

    remove_old_build_files()

    command = create_pyinstaller_command()

    print("PyInstaller çalıştırılıyor...")
    print()

    try:
        subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            check=True,
        )

    except subprocess.CalledProcessError as error:
        print()
        print("EXE oluşturma işlemi başarısız oldu.")
        print(f"Çıkış kodu: {error.returncode}")
        return

    if not OUTPUT_DIR.exists():
        print()
        print("PyInstaller tamamlandı ancak uygulama klasörü bulunamadı.")
        print(f"Beklenen klasör: {OUTPUT_DIR}")
        return

    create_portable_directories()
    copy_assets()
    print_result()


if __name__ == "__main__":
    main()