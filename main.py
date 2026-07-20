from tkinter import messagebox

import customtkinter as ctk

from app.database.database import Database
from app.ui.app_window import StockTrackingApp
from app.utils.paths import ensure_app_directories


def main() -> None:
    """Programın başlangıç noktası."""

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    application = StockTrackingApp()

    try:
        # Kaynak koddan veya taşınabilir EXE'den çalıştırılırken
        # gerekli klasörlerin bulunmasını garanti eder.
        ensure_app_directories()

        # Veritabanı yoksa tabloları ve varsayılan kullanıcıyı oluşturur.
        Database.initialize()

    except Exception as error:
        messagebox.showerror(
            title="Program Başlatılamadı",
            message=(
                "Program klasörleri veya veritabanı hazırlanırken "
                "bir hata oluştu.\n\n"
                f"Hata: {error}"
            ),
            parent=application,
        )

        application.destroy()
        return

    application.show_login()
    application.mainloop()


if __name__ == "__main__":
    main()