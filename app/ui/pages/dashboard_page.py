import os
from collections.abc import Callable
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.services.backup_service import BackupService
from app.services.dashboard_service import DashboardService
from app.services.settings_service import SettingsService
from app.ui.dialogs.change_credentials_dialog import (
    ChangeCredentialsDialog,
)
from app.ui.pages.personnel_page import PersonnelPage
from app.ui.pages.products_page import ProductsPage
from app.ui.pages.reports_page import ReportsPage
from app.ui.pages.stock_movements_page import StockMovementsPage
from app.utils.paths import BACKUPS_DIR


class DashboardPage(ctk.CTkFrame):
    """Programın ana ekranını ve sol menüsünü yönetir."""

    def __init__(
        self,
        master,
        username: str,
        on_logout: Callable[[], None],
        on_session_reset: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            fg_color="gray12",
        )

        self.username = username
        self.on_logout = on_logout
        self.on_session_reset = on_session_reset

        self.auto_backup_variable: ctk.BooleanVar | None = None
        self.backup_status_label: ctk.CTkLabel | None = None
        self.credentials_dialog: ChangeCredentialsDialog | None = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_sidebar()
        self.create_main_area()
        self.show_dashboard()

    def create_sidebar(self) -> None:
        """Sol taraftaki ana menüyü oluşturur."""

        self.sidebar = ctk.CTkFrame(
            self,
            width=230,
            corner_radius=0,
        )
        self.sidebar.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(8, weight=1)

        logo_label = ctk.CTkLabel(
            self.sidebar,
            text="Stok Takip",
            font=ctk.CTkFont(
                size=25,
                weight="bold",
            ),
        )
        logo_label.grid(
            row=0,
            column=0,
            padx=20,
            pady=(28, 30),
        )

        dashboard_button = self.create_menu_button(
            text="Ana Sayfa",
            command=self.show_dashboard,
        )
        dashboard_button.grid(
            row=1,
            column=0,
            padx=15,
            pady=5,
            sticky="ew",
        )

        products_button = self.create_menu_button(
            text="Ürünler",
            command=self.show_products,
        )
        products_button.grid(
            row=2,
            column=0,
            padx=15,
            pady=5,
            sticky="ew",
        )

        personnel_button = self.create_menu_button(
            text="Personeller",
            command=self.show_personnel,
        )
        personnel_button.grid(
            row=3,
            column=0,
            padx=15,
            pady=5,
            sticky="ew",
        )

        movements_button = self.create_menu_button(
            text="Stok Hareketleri",
            command=self.show_stock_movements,
        )
        movements_button.grid(
            row=4,
            column=0,
            padx=15,
            pady=5,
            sticky="ew",
        )

        reports_button = self.create_menu_button(
            text="Raporlar",
            command=self.show_reports,
        )
        reports_button.grid(
            row=5,
            column=0,
            padx=15,
            pady=5,
            sticky="ew",
        )

        settings_button = self.create_menu_button(
            text="Ayarlar",
            command=self.show_settings,
        )
        settings_button.grid(
            row=6,
            column=0,
            padx=15,
            pady=5,
            sticky="ew",
        )

        logout_button = ctk.CTkButton(
            self.sidebar,
            text="Çıkış Yap",
            height=42,
            fg_color="#B64646",
            hover_color="#923838",
            command=self.confirm_logout,
        )
        logout_button.grid(
            row=9,
            column=0,
            padx=15,
            pady=(0, 25),
            sticky="ew",
        )

    def create_menu_button(
        self,
        text: str,
        command: Callable[[], None],
    ) -> ctk.CTkButton:
        """Standart sol menü butonu oluşturur."""

        return ctk.CTkButton(
            self.sidebar,
            text=text,
            height=44,
            anchor="w",
            font=ctk.CTkFont(size=15),
            fg_color="transparent",
            hover_color="gray25",
            command=command,
        )

    def create_main_area(self) -> None:
        """Sağ taraftaki başlık ve içerik alanını oluşturur."""

        self.main_area = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color="transparent",
        )
        self.main_area.grid(
            row=0,
            column=1,
            sticky="nsew",
        )
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(1, weight=1)

        self.header = ctk.CTkFrame(
            self.main_area,
            height=85,
            corner_radius=0,
        )
        self.header.grid(
            row=0,
            column=0,
            sticky="ew",
        )
        self.header.grid_propagate(False)
        self.header.grid_columnconfigure(0, weight=1)

        self.page_title_label = ctk.CTkLabel(
            self.header,
            text="Ana Sayfa",
            font=ctk.CTkFont(
                size=26,
                weight="bold",
            ),
        )
        self.page_title_label.grid(
            row=0,
            column=0,
            padx=30,
            pady=25,
            sticky="w",
        )

        self.content_frame = ctk.CTkFrame(
            self.main_area,
            corner_radius=15,
        )
        self.content_frame.grid(
            row=1,
            column=0,
            padx=25,
            pady=25,
            sticky="nsew",
        )

    def show_dashboard(self) -> None:
        """Dashboard özet kartlarını gösterir."""

        self.clear_content()
        self.page_title_label.configure(text="Ana Sayfa")

        try:
            summary = DashboardService.get_summary()

        except Exception as error:
            messagebox.showerror(
                title="Dashboard Hatası",
                message=(
                    "Dashboard bilgileri alınamadı.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )

            summary = {
                "product_count": 0,
                "good_quantity": 0,
                "defective_quantity": 0,
                "today_movement_count": 0,
            }

        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_columnconfigure(1, weight=1)

        welcome_label = ctk.CTkLabel(
            self.content_frame,
            text="Hoş geldiniz",
            font=ctk.CTkFont(
                size=22,
                weight="bold",
            ),
        )
        welcome_label.grid(
            row=0,
            column=0,
            columnspan=2,
            padx=25,
            pady=(30, 20),
            sticky="w",
        )

        self.create_stat_card(
            row=1,
            column=0,
            title="Toplam Ürün Çeşidi",
            value=summary["product_count"],
            description="Sistemde kayıtlı aktif ürünler",
        )

        self.create_stat_card(
            row=1,
            column=1,
            title="Toplam Sağlam Stok",
            value=summary["good_quantity"],
            description="Kullanılabilir ürün miktarı",
        )

        self.create_stat_card(
            row=2,
            column=0,
            title="Toplam Arızalı Stok",
            value=summary["defective_quantity"],
            description="Arızalı olarak kayıtlı ürünler",
        )

        self.create_stat_card(
            row=2,
            column=1,
            title="Bugünkü İşlem",
            value=summary["today_movement_count"],
            description="Bugün kaydedilen stok hareketleri",
        )

    def show_products(self) -> None:
        """Ürün yönetimi sayfasını gösterir."""

        self.clear_content()
        self.page_title_label.configure(text="Ürünler")

        products_page = ProductsPage(
            master=self.content_frame,
        )
        products_page.pack(
            fill="both",
            expand=True,
        )

    def show_personnel(self) -> None:
        """Personel yönetimi sayfasını gösterir."""

        self.clear_content()
        self.page_title_label.configure(text="Personeller")

        personnel_page = PersonnelPage(
            master=self.content_frame,
        )
        personnel_page.pack(
            fill="both",
            expand=True,
        )

    def show_stock_movements(self) -> None:
        """Stok hareketleri sayfasını gösterir."""

        self.clear_content()
        self.page_title_label.configure(
            text="Stok Hareketleri"
        )

        movements_page = StockMovementsPage(
            master=self.content_frame,
        )
        movements_page.pack(
            fill="both",
            expand=True,
        )

    def show_reports(self) -> None:
        """Raporlama sayfasını gösterir."""

        self.clear_content()
        self.page_title_label.configure(
            text="Raporlar"
        )

        reports_page = ReportsPage(
            master=self.content_frame,
        )
        reports_page.pack(
            fill="both",
            expand=True,
        )

    def create_stat_card(
        self,
        row: int,
        column: int,
        title: str,
        value: int,
        description: str,
    ) -> None:
        """Dashboard üzerinde bilgi kartı oluşturur."""

        card = ctk.CTkFrame(
            self.content_frame,
            height=155,
            corner_radius=14,
        )
        card.grid(
            row=row,
            column=column,
            padx=15,
            pady=12,
            sticky="nsew",
        )
        card.grid_propagate(False)
        card.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        )
        title_label.grid(
            row=0,
            column=0,
            padx=22,
            pady=(20, 5),
            sticky="w",
        )

        value_label = ctk.CTkLabel(
            card,
            text=str(value),
            font=ctk.CTkFont(
                size=34,
                weight="bold",
            ),
        )
        value_label.grid(
            row=1,
            column=0,
            padx=22,
            pady=2,
            sticky="w",
        )

        description_label = ctk.CTkLabel(
            card,
            text=description,
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
        )
        description_label.grid(
            row=2,
            column=0,
            padx=22,
            pady=(2, 15),
            sticky="w",
        )

    def show_settings(self) -> None:
        """Program ayarları sayfasını gösterir."""

        self.clear_content()
        self.page_title_label.configure(text="Ayarlar")

        settings_scroll = ctk.CTkScrollableFrame(
            self.content_frame,
            fg_color="transparent",
        )
        settings_scroll.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=15,
        )

        title_label = ctk.CTkLabel(
            settings_scroll,
            text="Program Ayarları",
            font=ctk.CTkFont(
                size=26,
                weight="bold",
            ),
        )
        title_label.pack(
            anchor="w",
            padx=10,
            pady=(5, 20),
        )

        account_card = ctk.CTkFrame(
            settings_scroll,
            corner_radius=14,
        )
        account_card.pack(
            fill="x",
            padx=5,
            pady=(0, 15),
        )

        account_title = ctk.CTkLabel(
            account_card,
            text="Kullanıcı ve Şifre",
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
        )
        account_title.pack(
            anchor="w",
            padx=25,
            pady=(22, 18),
        )

        credentials_button = ctk.CTkButton(
            account_card,
            text="Kullanıcı Bilgilerini Değiştir",
            width=230,
            height=42,
            command=self.open_credentials_settings,
        )
        credentials_button.pack(
            anchor="w",
            padx=25,
            pady=(0, 25),
        )

        backup_card = ctk.CTkFrame(
            settings_scroll,
            corner_radius=14,
        )
        backup_card.pack(
            fill="x",
            padx=5,
            pady=15,
        )

        backup_title = ctk.CTkLabel(
            backup_card,
            text="Veritabanı Yedekleme",
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
        )
        backup_title.pack(
            anchor="w",
            padx=25,
            pady=(22, 5),
        )

        backup_description = ctk.CTkLabel(
            backup_card,
            text="Yedekten geri yükleme mevcut verilerin yerine geçer.",
            font=ctk.CTkFont(size=14),
            text_color=("gray40", "gray70"),
            wraplength=800,
            justify="left",
        )
        backup_description.pack(
            anchor="w",
            padx=25,
            pady=(0, 15),
        )

        automatic_backup_enabled = (
            SettingsService.get_boolean(
                setting_key="automatic_backup",
                default_value=True,
            )
        )

        self.auto_backup_variable = ctk.BooleanVar(
            value=automatic_backup_enabled
        )

        auto_backup_switch = ctk.CTkSwitch(
            backup_card,
            text="Program kapanırken otomatik yedek oluştur",
            variable=self.auto_backup_variable,
            command=self.change_automatic_backup_setting,
        )
        auto_backup_switch.pack(
            anchor="w",
            padx=25,
            pady=(0, 18),
        )

        backup_button_frame = ctk.CTkFrame(
            backup_card,
            fg_color="transparent",
        )
        backup_button_frame.pack(
            anchor="w",
            padx=20,
            pady=(0, 12),
        )

        create_backup_button = ctk.CTkButton(
            backup_button_frame,
            text="Yedek Oluştur",
            width=155,
            height=42,
            command=self.create_manual_backup,
        )
        create_backup_button.grid(
            row=0,
            column=0,
            padx=5,
            pady=5,
        )

        restore_backup_button = ctk.CTkButton(
            backup_button_frame,
            text="Yedekten Geri Yükle",
            width=180,
            height=42,
            fg_color="#B57924",
            hover_color="#8F5F1D",
            command=self.restore_database_backup,
        )
        restore_backup_button.grid(
            row=0,
            column=1,
            padx=5,
            pady=5,
        )

        open_folder_button = ctk.CTkButton(
            backup_button_frame,
            text="Yedek Klasörünü Aç",
            width=175,
            height=42,
            fg_color=("gray55", "gray32"),
            hover_color=("gray45", "gray42"),
            command=self.open_backup_folder,
        )
        open_folder_button.grid(
            row=0,
            column=2,
            padx=5,
            pady=5,
        )

        backup_path_label = ctk.CTkLabel(
            backup_card,
            text=f"Yedek klasörü: {BACKUPS_DIR}",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
            wraplength=800,
            justify="left",
        )
        backup_path_label.pack(
            anchor="w",
            padx=25,
            pady=(0, 8),
        )

        self.backup_status_label = ctk.CTkLabel(
            backup_card,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#66BB6A",
            wraplength=800,
            justify="left",
        )
        self.backup_status_label.pack(
            anchor="w",
            padx=25,
            pady=(0, 22),
        )

    def open_credentials_settings(self) -> None:
        """Kullanıcı bilgileri penceresini tek örnek olarak açar."""

        if (
            self.credentials_dialog is not None
            and self.credentials_dialog.winfo_exists()
        ):
            self.credentials_dialog.lift()
            return

        self.credentials_dialog = ChangeCredentialsDialog(
            master=self,
            on_success=self.on_session_reset,
        )

    def change_automatic_backup_setting(self) -> None:
        """Otomatik yedekleme ayarını günceller."""

        if self.auto_backup_variable is None:
            return

        enabled = self.auto_backup_variable.get()

        try:
            SettingsService.set_boolean(
                setting_key="automatic_backup",
                setting_value=enabled,
            )

        except Exception as error:
            messagebox.showerror(
                title="Ayar Kaydedilemedi",
                message=(
                    "Otomatik yedekleme ayarı kaydedilemedi.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if self.backup_status_label is not None:
            self.backup_status_label.configure(
                text=(
                    "Otomatik yedekleme açıldı."
                    if enabled
                    else "Otomatik yedekleme kapatıldı."
                ),
                text_color="#66BB6A",
            )

    def create_manual_backup(self) -> None:
        """Kullanıcı isteğiyle yeni veritabanı yedeği oluşturur."""

        try:
            backup_path = BackupService.create_backup(
                prefix="manuel_yedek"
            )

        except Exception as error:
            messagebox.showerror(
                title="Yedek Oluşturulamadı",
                message=(
                    "Veritabanı yedeği oluşturulurken hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if self.backup_status_label is not None:
            self.backup_status_label.configure(
                text=f"Yedek oluşturuldu: {backup_path.name}",
                text_color="#66BB6A",
            )

        open_folder = messagebox.askyesno(
            title="Yedek Oluşturuldu",
            message=(
                "Veritabanı yedeği başarıyla oluşturuldu.\n\n"
                f"Dosya:\n{backup_path}\n\n"
                "Yedek klasörü açılsın mı?"
            ),
            parent=self,
        )

        if open_folder:
            self.open_backup_folder()

    def restore_database_backup(self) -> None:
        """Seçilen veritabanı yedeğini geri yükler."""

        BACKUPS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        selected_path = filedialog.askopenfilename(
            parent=self,
            title="Geri Yüklenecek Veritabanı Yedeğini Seç",
            initialdir=str(BACKUPS_DIR),
            filetypes=[
                ("SQLite veritabanı", "*.db *.sqlite *.sqlite3"),
                ("Bütün dosyalar", "*.*"),
            ],
        )

        if not selected_path:
            return

        valid, validation_message = (
            BackupService.validate_backup(
                selected_path
            )
        )

        if not valid:
            messagebox.showerror(
                title="Geçersiz Yedek",
                message=validation_message,
                parent=self,
            )
            return

        confirmed = messagebox.askyesno(
            title="Yedekten Geri Yükle",
            message=(
                "Seçilen yedek mevcut program verilerinin "
                "yerine yüklenecektir.\n\n"
                "Geri yükleme başlamadan önce mevcut verilerin "
                "güvenlik yedeği otomatik olarak oluşturulacaktır.\n\n"
                "Devam etmek istediğinize emin misiniz?"
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            restored_path, safety_backup = (
                BackupService.restore_backup(
                    selected_path
                )
            )

        except Exception as error:
            messagebox.showerror(
                title="Geri Yükleme Başarısız",
                message=(
                    "Veritabanı geri yüklenirken hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        messagebox.showinfo(
            title="Geri Yükleme Tamamlandı",
            message=(
                "Veritabanı başarıyla geri yüklendi.\n\n"
                f"Geri yüklenen dosya:\n{restored_path}\n\n"
                f"Önceki verilerin güvenlik yedeği:\n"
                f"{safety_backup}\n\n"
                "Geri yüklenen kullanıcı bilgileriyle yeniden "
                "giriş yapmalısınız."
            ),
            parent=self,
        )

        self.on_session_reset()

    def open_backup_folder(self) -> None:
        """Yedek klasörünü Windows Gezgini'nde açar."""

        BACKUPS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        try:
            os.startfile(str(BACKUPS_DIR))

        except OSError as error:
            messagebox.showerror(
                title="Yedek Klasörü Açılamadı",
                message=(
                    "Yedek klasörü açılırken hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )

    def confirm_logout(self) -> None:
        """Çıkış işlemi için kullanıcıdan onay alır."""

        confirmed = messagebox.askyesno(
            title="Çıkış Yap",
            message="Programdan çıkış yapmak istediğinize emin misiniz?",
            parent=self,
        )

        if confirmed:
            self.on_logout()

    def clear_content(self) -> None:
        """İçerik alanındaki mevcut bileşenleri temizler."""

        for widget in self.content_frame.winfo_children():
            widget.destroy()