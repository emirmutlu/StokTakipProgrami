from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk

from app.services.auth_service import AuthService


class LoginPage(ctk.CTkFrame):
    """Program giriş ekranı."""

    def __init__(
        self,
        master,
        on_login_success: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")

        self.on_login_success = on_login_success

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.login_card = ctk.CTkFrame(
            self,
            width=420,
            height=420,
            corner_radius=20,
        )
        self.login_card.grid(
            row=0,
            column=0,
            padx=30,
            pady=30,
        )
        self.login_card.grid_propagate(False)

        self.login_card.grid_columnconfigure(0, weight=1)

        self.title_label = ctk.CTkLabel(
            self.login_card,
            text="Stok Takip Programı",
            font=ctk.CTkFont(
                size=28,
                weight="bold",
            ),
        )
        self.title_label.grid(
            row=0,
            column=0,
            padx=35,
            pady=(55, 30),
        )

        self.username_entry = ctk.CTkEntry(
            self.login_card,
            width=330,
            height=45,
            placeholder_text="Kullanıcı adı",
        )
        self.username_entry.grid(
            row=1,
            column=0,
            padx=35,
            pady=8,
        )


        self.password_entry = ctk.CTkEntry(
            self.login_card,
            width=330,
            height=45,
            placeholder_text="Şifre",
            show="●",
        )
        self.password_entry.grid(
            row=2,
            column=0,
            padx=35,
            pady=8,
        )

        self.show_password_variable = ctk.BooleanVar(value=False)

        self.show_password_checkbox = ctk.CTkCheckBox(
            self.login_card,
            text="Şifreyi göster",
            variable=self.show_password_variable,
            command=self.toggle_password_visibility,
        )
        self.show_password_checkbox.grid(
            row=3,
            column=0,
            padx=45,
            pady=(8, 15),
            sticky="w",
        )

        self.login_button = ctk.CTkButton(
            self.login_card,
            text="Giriş Yap",
            width=330,
            height=45,
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
            command=self.login,
        )
        self.login_button.grid(
            row=4,
            column=0,
            padx=35,
            pady=(8, 15),
        )

        self.status_label = ctk.CTkLabel(
            self.login_card,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#E57373",
        )
        self.status_label.grid(
            row=5,
            column=0,
            padx=35,
            pady=(0, 10),
        )



        self.password_entry.bind(
            "<Return>",
            lambda _event: self.login(),
        )

        self.username_entry.bind(
            "<Return>",
            lambda _event: self.password_entry.focus(),
        )

        self.username_entry.focus()

    def toggle_password_visibility(self) -> None:
        """Şifrenin görünürlük durumunu değiştirir."""

        if self.show_password_variable.get():
            self.password_entry.configure(show="")
        else:
            self.password_entry.configure(show="●")

    def login(self) -> None:
        """Giriş bilgilerini kontrol eder."""

        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self.status_label.configure(
                text="Kullanıcı adı ve şifre boş bırakılamaz."
            )
            return

        try:
            login_successful = AuthService.authenticate(
                username=username,
                password=password,
            )

        except Exception as error:
            messagebox.showerror(
                title="Veritabanı Hatası",
                message=(
                    "Giriş sırasında bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not login_successful:
            self.status_label.configure(
                text="Kullanıcı adı veya şifre yanlış."
            )

            self.password_entry.delete(0, "end")
            self.password_entry.focus()
            return

        self.status_label.configure(text="")
        self.password_entry.delete(0, "end")

        self.on_login_success(username)