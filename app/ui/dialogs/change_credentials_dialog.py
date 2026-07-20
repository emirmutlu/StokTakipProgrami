from collections.abc import Callable
from tkinter import TclError, messagebox

import customtkinter as ctk

from app.services.auth_service import AuthService


class ChangeCredentialsDialog(ctk.CTkToplevel):
    """Kullanıcı adı ve şifre değiştirme penceresi."""

    def __init__(
        self,
        master,
        on_success: Callable[[], None],
    ) -> None:
        super().__init__(master)

        self.on_success = on_success

        self.title("Kullanıcı Bilgilerini Değiştir")
        self.set_initial_geometry()
        self.resizable(False, False)

        self.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            self,
            text="Kullanıcı Bilgilerini Değiştir",
            font=ctk.CTkFont(
                size=24,
                weight="bold",
            ),
        )
        self.title_label.grid(
            row=0,
            column=0,
            padx=35,
            pady=(30, 8),
        )

        self.info_label = ctk.CTkLabel(
            self,
            text=(
                "Yeni şifre belirlemek istemiyorsanız "
                "şifre alanlarını boş bırakın."
            ),
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
            wraplength=400,
        )
        self.info_label.grid(
            row=1,
            column=0,
            padx=35,
            pady=(0, 20),
        )

        self.current_password_entry = ctk.CTkEntry(
            self,
            width=400,
            height=44,
            placeholder_text="Mevcut şifre",
            show="●",
        )
        self.current_password_entry.grid(
            row=2,
            column=0,
            padx=35,
            pady=8,
        )

        self.username_entry = ctk.CTkEntry(
            self,
            width=400,
            height=44,
            placeholder_text="Yeni kullanıcı adı",
        )
        self.username_entry.grid(
            row=3,
            column=0,
            padx=35,
            pady=8,
        )

        current_username = AuthService.get_username()

        if current_username:
            self.username_entry.insert(0, current_username)

        self.new_password_entry = ctk.CTkEntry(
            self,
            width=400,
            height=44,
            placeholder_text="Yeni şifre",
            show="●",
        )
        self.new_password_entry.grid(
            row=4,
            column=0,
            padx=35,
            pady=8,
        )

        self.repeat_password_entry = ctk.CTkEntry(
            self,
            width=400,
            height=44,
            placeholder_text="Yeni şifre tekrar",
            show="●",
        )
        self.repeat_password_entry.grid(
            row=5,
            column=0,
            padx=35,
            pady=8,
        )

        self.show_password_variable = ctk.BooleanVar(value=False)

        self.show_password_checkbox = ctk.CTkCheckBox(
            self,
            text="Şifreleri göster",
            variable=self.show_password_variable,
            command=self.toggle_password_visibility,
        )
        self.show_password_checkbox.grid(
            row=6,
            column=0,
            padx=50,
            pady=(8, 16),
            sticky="w",
        )

        self.status_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#E57373",
            wraplength=400,
        )
        self.status_label.grid(
            row=7,
            column=0,
            padx=35,
            pady=(0, 8),
        )

        self.button_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.button_frame.grid(
            row=8,
            column=0,
            padx=35,
            pady=(8, 25),
        )

        self.cancel_button = ctk.CTkButton(
            self.button_frame,
            text="İptal",
            width=150,
            height=42,
            fg_color=("gray65", "gray30"),
            hover_color=("gray55", "gray40"),
            command=self.close_dialog,
        )
        self.cancel_button.grid(
            row=0,
            column=0,
            padx=6,
        )

        self.save_button = ctk.CTkButton(
            self.button_frame,
            text="Kaydet",
            width=150,
            height=42,
            command=self.save,
        )
        self.save_button.grid(
            row=0,
            column=1,
            padx=6,
        )

        self.bind(
            "<Return>",
            lambda _event: self.save(),
        )

        self.protocol("WM_DELETE_WINDOW", self.close_dialog)
        self.after_idle(self.activate_dialog)

    def activate_dialog(self) -> None:
        """Pencere görünür olduğunda modal davranışı etkinleştirir."""

        if not self.winfo_exists():
            return

        try:
            self.lift()
            self.grab_set()
            self.current_password_entry.focus_set()
        except TclError:
            return

    def close_dialog(self) -> None:
        """Modal kilidi güvenli biçimde bırakarak pencereyi kapatır."""

        try:
            if self.grab_current() == self:
                self.grab_release()
        except TclError:
            pass

        if self.winfo_exists():
            self.destroy()

    def set_initial_geometry(self) -> None:
        """Pencerenin ilk boyutunu ve konumunu görünmeden önce belirler."""

        parent = self.master.winfo_toplevel()
        parent.update_idletasks()

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        width = min(500, max(420, screen_width - 40))
        height = min(560, max(480, screen_height - 80))

        parent_width = max(parent.winfo_width(), 1)
        parent_height = max(parent.winfo_height(), 1)

        position_x = parent.winfo_x() + (parent_width - width) // 2
        position_y = parent.winfo_y() + (parent_height - height) // 2

        position_x = max(10, min(position_x, screen_width - width - 10))
        position_y = max(10, min(position_y, screen_height - height - 50))

        self.geometry(f"{width}x{height}+{position_x}+{position_y}")

    def toggle_password_visibility(self) -> None:
        """Bütün şifre alanlarının görünürlüğünü değiştirir."""

        show_value = "" if self.show_password_variable.get() else "●"

        self.current_password_entry.configure(show=show_value)
        self.new_password_entry.configure(show=show_value)
        self.repeat_password_entry.configure(show=show_value)

    def save(self) -> None:
        """Girilen bilgileri doğrular ve kullanıcıyı günceller."""

        current_password = self.current_password_entry.get()
        new_username = self.username_entry.get().strip()
        new_password = self.new_password_entry.get()
        repeated_password = self.repeat_password_entry.get()

        if not current_password:
            self.status_label.configure(
                text="Mevcut şifrenizi yazmalısınız."
            )
            return

        if not new_username:
            self.status_label.configure(
                text="Kullanıcı adı boş bırakılamaz."
            )
            return

        if new_password != repeated_password:
            self.status_label.configure(
                text="Yeni şifre ve şifre tekrarı aynı değil."
            )
            return

        try:
            success, message = AuthService.change_credentials(
                current_password=current_password,
                new_username=new_username,
                new_password=new_password,
            )

        except Exception as error:
            messagebox.showerror(
                title="Kullanıcı Güncellenemedi",
                message=(
                    "İşlem sırasında bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not success:
            self.status_label.configure(text=message)
            return

        messagebox.showinfo(
            title="İşlem Başarılı",
            message=(
                f"{message}\n\n"
                "Yeni bilgilerinizle tekrar giriş yapmalısınız."
            ),
            parent=self,
        )

        self.destroy()
        self.on_success()