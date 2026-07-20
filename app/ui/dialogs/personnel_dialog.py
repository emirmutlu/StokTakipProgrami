from collections.abc import Callable
from tkinter import TclError, messagebox

import customtkinter as ctk

from app.services.personnel_service import PersonnelService


class PersonnelDialog(ctk.CTkToplevel):
    """Personel ekleme ve düzenleme penceresi."""

    def __init__(
        self,
        master,
        on_success: Callable[[], None],
        personnel_id: int | None = None,
    ) -> None:
        super().__init__(master)

        self.on_success = on_success
        self.personnel_id = personnel_id
        self.personnel = None

        if personnel_id is not None:
            self.personnel = PersonnelService.get_personnel(personnel_id)

            if self.personnel is None:
                messagebox.showerror(
                    title="Personel Bulunamadı",
                    message="Düzenlenecek personel bulunamadı.",
                    parent=master,
                )
                self.destroy()
                return

        self.title(
            "Yeni Personel Ekle"
            if personnel_id is None
            else "Personeli Düzenle"
        )
        self.set_initial_geometry()
        self.minsize(480, 300)
        self.resizable(True, True)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_widgets()
        self.load_data()

        self.bind("<Escape>", lambda _event: self.close_dialog())
        self.bind("<Return>", lambda _event: self.save())
        self.protocol("WM_DELETE_WINDOW", self.close_dialog)
        self.after_idle(self.activate_dialog)

    def create_widgets(self) -> None:
        """Pencere bileşenlerini oluşturur."""

        container = ctk.CTkFrame(self, corner_radius=14)
        container.grid(
            row=0,
            column=0,
            padx=25,
            pady=25,
            sticky="nsew",
        )
        container.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            container,
            text=(
                "Yeni Personel"
                if self.personnel_id is None
                else "Personel Bilgisini Düzenle"
            ),
            font=ctk.CTkFont(size=23, weight="bold"),
        )
        title_label.grid(
            row=0,
            column=0,
            padx=25,
            pady=(25, 22),
        )

        name_label = ctk.CTkLabel(
            container,
            text="Ad Soyad",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        name_label.grid(
            row=1,
            column=0,
            padx=30,
            pady=(0, 5),
            sticky="w",
        )

        self.name_entry = ctk.CTkEntry(
            container,
            height=44,
            placeholder_text="Örnek: Ahmet Yılmaz",
        )
        self.name_entry.grid(
            row=2,
            column=0,
            padx=30,
            pady=(0, 10),
            sticky="ew",
        )

        self.status_label = ctk.CTkLabel(
            container,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#E57373",
            wraplength=420,
        )
        self.status_label.grid(
            row=3,
            column=0,
            padx=30,
            pady=(0, 10),
        )

        action_frame = ctk.CTkFrame(container, fg_color="transparent")
        action_frame.grid(
            row=4,
            column=0,
            padx=25,
            pady=(5, 25),
        )

        cancel_button = ctk.CTkButton(
            action_frame,
            text="İptal",
            width=145,
            height=42,
            fg_color="gray30",
            hover_color="gray40",
            command=self.close_dialog,
        )
        cancel_button.grid(row=0, column=0, padx=6)

        save_button = ctk.CTkButton(
            action_frame,
            text="Kaydet",
            width=145,
            height=42,
            command=self.save,
        )
        save_button.grid(row=0, column=1, padx=6)

    def load_data(self) -> None:
        """Düzenleme sırasında mevcut adı yükler."""

        if self.personnel is not None:
            self.name_entry.insert(0, str(self.personnel["full_name"]))


    def save(self) -> None:
        """Personel bilgisini doğrular ve kaydeder."""

        self.status_label.configure(text="")
        full_name = self.name_entry.get().strip()

        try:
            if self.personnel_id is None:
                success, message = PersonnelService.create_personnel(full_name)
            else:
                success, message = PersonnelService.update_personnel(
                    personnel_id=self.personnel_id,
                    full_name=full_name,
                )
        except Exception as error:
            messagebox.showerror(
                title="Personel Kaydedilemedi",
                message=(
                    "Personel kaydedilirken beklenmeyen bir hata oluştu.\n\n"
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
            message=message,
            parent=self,
        )
        self.close_dialog()
        self.on_success()

    def activate_dialog(self) -> None:
        """Pencere görünür olduğunda modal davranışı etkinleştirir."""

        if not self.winfo_exists():
            return

        try:
            self.lift()
            self.grab_set()
            self.name_entry.focus_set()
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

        width = min(520, max(480, screen_width - 40))
        height = min(330, max(300, screen_height - 80))

        parent_width = max(parent.winfo_width(), 1)
        parent_height = max(parent.winfo_height(), 1)

        position_x = parent.winfo_x() + (parent_width - width) // 2
        position_y = parent.winfo_y() + (parent_height - height) // 2

        position_x = max(10, min(position_x, screen_width - width - 10))
        position_y = max(10, min(position_y, screen_height - height - 50))

        self.geometry(f"{width}x{height}+{position_x}+{position_y}")
