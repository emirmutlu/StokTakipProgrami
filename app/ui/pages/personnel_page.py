from functools import partial
from tkinter import messagebox

import customtkinter as ctk

from app.services.personnel_service import PersonnelService
from app.ui.dialogs.personnel_dialog import PersonnelDialog


class PersonnelPage(ctk.CTkFrame):
    """Personel ekleme, arama, düzenleme ve pasife alma ekranı."""

    def __init__(self, master) -> None:
        super().__init__(master, fg_color="transparent")

        self.personnel_dialog: PersonnelDialog | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.create_header()
        self.create_personnel_list()
        self.refresh_personnel()

    def create_header(self) -> None:
        """Arama ve personel ekleme alanını oluşturur."""

        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(
            row=0,
            column=0,
            padx=20,
            pady=(20, 10),
            sticky="ew",
        )
        header_frame.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            header_frame,
            height=42,
            placeholder_text="Personel adında ara",
        )
        self.search_entry.grid(
            row=0,
            column=0,
            padx=(0, 8),
            sticky="ew",
        )
        self.search_entry.bind(
            "<Return>",
            lambda _event: self.refresh_personnel(),
        )

        search_button = ctk.CTkButton(
            header_frame,
            text="Ara",
            width=90,
            height=42,
            command=self.refresh_personnel,
        )
        search_button.grid(row=0, column=1, padx=4)

        clear_button = ctk.CTkButton(
            header_frame,
            text="Temizle",
            width=90,
            height=42,
            fg_color="gray30",
            hover_color="gray40",
            command=self.clear_search,
        )
        clear_button.grid(row=0, column=2, padx=4)

        add_button = ctk.CTkButton(
            header_frame,
            text="Yeni Personel Ekle",
            width=165,
            height=42,
            command=self.open_add_personnel,
        )
        add_button.grid(row=0, column=3, padx=(10, 0))

    def create_personnel_list(self) -> None:
        """Kaydırılabilir personel listesini oluşturur."""

        self.personnel_list_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=12,
        )
        self.personnel_list_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=(5, 20),
            sticky="nsew",
        )
        self.personnel_list_frame.grid_columnconfigure(0, weight=1)

    def refresh_personnel(self) -> None:
        """Personel listesini veritabanından yeniden yükler."""

        for widget in self.personnel_list_frame.winfo_children():
            widget.destroy()

        try:
            personnel_rows = PersonnelService.list_personnel(
                self.search_entry.get().strip()
            )
        except Exception as error:
            messagebox.showerror(
                title="Personeller Yüklenemedi",
                message=(
                    "Personel listesi alınırken bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not personnel_rows:
            empty_label = ctk.CTkLabel(
                self.personnel_list_frame,
                text=(
                    "Aramanıza uygun personel bulunamadı."
                    if self.search_entry.get().strip()
                    else "Henüz kayıtlı aktif personel bulunmuyor."
                ),
                font=ctk.CTkFont(size=17),
                text_color="gray70",
            )
            empty_label.grid(row=0, column=0, padx=30, pady=80)
            return

        for row_index, personnel in enumerate(personnel_rows):
            self.create_personnel_card(row_index, personnel)

    def create_personnel_card(self, row_index: int, personnel) -> None:
        """Tek personel kartı oluşturur."""

        card = ctk.CTkFrame(
            self.personnel_list_frame,
            height=105,
            corner_radius=12,
        )
        card.grid(
            row=row_index,
            column=0,
            padx=8,
            pady=7,
            sticky="ew",
        )
        card.grid_propagate(False)
        card.grid_columnconfigure(0, weight=1)

        name_label = ctk.CTkLabel(
            card,
            text=str(personnel["full_name"]),
            font=ctk.CTkFont(size=19, weight="bold"),
        )
        name_label.grid(
            row=0,
            column=0,
            padx=24,
            pady=(20, 4),
            sticky="w",
        )

        info_label = ctk.CTkLabel(
            card,
            text=f"Kayıt tarihi: {personnel['created_at']}",
            font=ctk.CTkFont(size=13),
            text_color="gray70",
        )
        info_label.grid(
            row=1,
            column=0,
            padx=24,
            pady=(0, 18),
            sticky="w",
        )

        action_frame = ctk.CTkFrame(card, fg_color="transparent")
        action_frame.grid(
            row=0,
            column=1,
            rowspan=2,
            padx=20,
            pady=15,
        )

        personnel_id = int(personnel["id"])
        full_name = str(personnel["full_name"])

        edit_button = ctk.CTkButton(
            action_frame,
            text="Düzenle",
            width=115,
            height=36,
            command=partial(self.open_edit_personnel, personnel_id),
        )
        edit_button.grid(row=0, column=0, padx=5)

        archive_button = ctk.CTkButton(
            action_frame,
            text="Pasife Al",
            width=115,
            height=36,
            fg_color="#B64646",
            hover_color="#923838",
            command=partial(
                self.archive_personnel,
                personnel_id,
                full_name,
            ),
        )
        archive_button.grid(row=0, column=1, padx=5)

    def open_add_personnel(self) -> None:
        """Yeni personel penceresini tek örnek olarak açar."""

        if (
            self.personnel_dialog is not None
            and self.personnel_dialog.winfo_exists()
        ):
            self.personnel_dialog.lift()
            return

        self.personnel_dialog = PersonnelDialog(
            master=self,
            on_success=self.refresh_personnel,
        )

    def open_edit_personnel(self, personnel_id: int) -> None:
        """Personel düzenleme penceresini tek örnek olarak açar."""

        if (
            self.personnel_dialog is not None
            and self.personnel_dialog.winfo_exists()
        ):
            self.personnel_dialog.lift()
            return

        self.personnel_dialog = PersonnelDialog(
            master=self,
            personnel_id=personnel_id,
            on_success=self.refresh_personnel,
        )

    def archive_personnel(
        self,
        personnel_id: int,
        full_name: str,
    ) -> None:
        """Personeli onay sonrasında aktif listeden kaldırır."""

        confirmed = messagebox.askyesno(
            title="Personeli Pasife Al",
            message=(
                f"'{full_name}' adlı personeli aktif listeden kaldırmak "
                "istediğinize emin misiniz?\n\n"
                "Eski stok hareketleri ve rapor kayıtları korunacaktır."
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            success, message = PersonnelService.archive_personnel(personnel_id)
        except Exception as error:
            messagebox.showerror(
                title="Personel Pasife Alınamadı",
                message=(
                    "İşlem sırasında beklenmeyen bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not success:
            messagebox.showerror(
                title="Personel Pasife Alınamadı",
                message=message,
                parent=self,
            )
            return

        messagebox.showinfo(
            title="İşlem Başarılı",
            message=message,
            parent=self,
        )
        self.refresh_personnel()

    def clear_search(self) -> None:
        """Arama alanını temizler."""

        self.search_entry.delete(0, "end")
        self.refresh_personnel()
