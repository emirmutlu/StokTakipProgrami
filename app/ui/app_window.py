from tkinter import messagebox

import customtkinter as ctk

from app.services.backup_service import BackupService
from app.services.settings_service import SettingsService
from app.ui.pages.dashboard_page import DashboardPage
from app.ui.pages.login_page import LoginPage


class StockTrackingApp(ctk.CTk):
    """Programın ana penceresi."""

    def __init__(self) -> None:
        # Uygulama hangi Windows tema ayarında açılırsa açılsın
        # CustomTkinter arayüzü sabit koyu görünür.
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        super().__init__()

        self.title("Stok Takip Programı")
        self.geometry("1200x750")
        self.minsize(1000, 650)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.current_page: ctk.CTkFrame | None = None
        self.is_closing = False

        self.protocol(
            "WM_DELETE_WINDOW",
            self.close_application,
        )

        self.center_window()

    def center_window(self) -> None:
        """Pencereyi ekranın ortasına yerleştirir."""

        self.update_idletasks()

        window_width = 1200
        window_height = 750

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        position_x = max(
            0,
            (screen_width - window_width) // 2,
        )

        position_y = max(
            0,
            (screen_height - window_height) // 2,
        )

        self.geometry(
            f"{window_width}x{window_height}"
            f"+{position_x}+{position_y}"
        )

    def show_login(self) -> None:
        """Giriş ekranını açar."""

        self.clear_current_page()

        self.current_page = LoginPage(
            master=self,
            on_login_success=self.show_dashboard,
        )

        self.current_page.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

    def show_dashboard(self, username: str) -> None:
        """Ana ekranı açar."""

        self.clear_current_page()

        self.current_page = DashboardPage(
            master=self,
            username=username,
            on_logout=self.show_login,
            on_session_reset=self.show_login,
        )

        self.current_page.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

    def clear_current_page(self) -> None:
        """Açık olan sayfayı kapatır."""

        if self.current_page is not None:
            self.current_page.destroy()
            self.current_page = None

    def close_application(self) -> None:
        """Otomatik yedek alarak programı güvenli şekilde kapatır."""

        if self.is_closing:
            return

        self.is_closing = True

        try:
            automatic_backup = SettingsService.get_boolean(
                setting_key="automatic_backup",
                default_value=True,
            )

            if automatic_backup:
                BackupService.create_backup(
                    prefix="otomatik_yedek"
                )

        except Exception as error:
            close_anyway = messagebox.askyesno(
                title="Otomatik Yedekleme Başarısız",
                message=(
                    "Program kapatılırken otomatik yedek "
                    "oluşturulamadı.\n\n"
                    f"Hata: {error}\n\n"
                    "Program yine de kapatılsın mı?"
                ),
                parent=self,
            )

            if not close_anyway:
                self.is_closing = False
                return

        self.destroy()