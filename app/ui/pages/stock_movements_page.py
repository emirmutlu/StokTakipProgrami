from functools import partial
from tkinter import messagebox

import customtkinter as ctk

from app.services.stock_movement_service import (
    StockMovementService,
)
from app.ui.dialogs.stock_movement_dialog import (
    StockMovementDialog,
)


class StockMovementsPage(ctk.CTkFrame):
    """Stok hareketlerini ve işlem loglarını gösterir."""

    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color="transparent",
        )

        self.stock_movement_dialog: StockMovementDialog | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.create_header()
        self.create_legend()
        self.create_movement_list()
        self.refresh_movements()

    def create_header(self) -> None:
        """Arama ve yeni stok işlemi alanını oluşturur."""

        header_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        header_frame.grid(
            row=0,
            column=0,
            padx=20,
            pady=(20, 8),
            sticky="ew",
        )
        header_frame.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            header_frame,
            height=42,
            placeholder_text=(
                "Ürün, kişi veya açıklama içinde ara"
            ),
        )
        self.search_entry.grid(
            row=0,
            column=0,
            padx=(0, 8),
            sticky="ew",
        )

        self.search_entry.bind(
            "<Return>",
            lambda _event: self.refresh_movements(),
        )

        search_button = ctk.CTkButton(
            header_frame,
            text="Ara",
            width=90,
            height=42,
            command=self.refresh_movements,
        )
        search_button.grid(
            row=0,
            column=1,
            padx=4,
        )

        clear_button = ctk.CTkButton(
            header_frame,
            text="Temizle",
            width=90,
            height=42,
            fg_color=("gray60", "gray30"),
            hover_color=("gray50", "gray40"),
            command=self.clear_search,
        )
        clear_button.grid(
            row=0,
            column=2,
            padx=4,
        )

        add_button = ctk.CTkButton(
            header_frame,
            text="Yeni Stok İşlemi",
            width=160,
            height=42,
            command=self.open_new_movement,
        )
        add_button.grid(
            row=0,
            column=3,
            padx=(10, 0),
        )

    def create_legend(self) -> None:
        """Stok hareketi renklerinin açıklamasını gösterir."""

        legend_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        legend_frame.grid(
            row=1,
            column=0,
            padx=24,
            pady=(0, 8),
            sticky="w",
        )

        self.create_legend_item(
            legend_frame,
            column=0,
            text="Stok Girişi",
            text_color="#66BB6A",
        )

        self.create_legend_item(
            legend_frame,
            column=1,
            text="Stok Çıkışı",
            text_color="#EF9A9A",
        )

        self.create_legend_item(
            legend_frame,
            column=2,
            text="Arızalı Ürün İşlemi",
            text_color="#FBC02D",
        )

    @staticmethod
    def create_legend_item(
        master,
        column: int,
        text: str,
        text_color: str,
    ) -> None:
        """Renk açıklaması oluşturur."""

        label = ctk.CTkLabel(
            master,
            text=f"● {text}",
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
            text_color=text_color,
        )
        label.grid(
            row=0,
            column=column,
            padx=(0, 20),
        )

    def create_movement_list(self) -> None:
        """Kaydırılabilir stok hareketleri listesini oluşturur."""

        self.movement_list_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=12,
        )
        self.movement_list_frame.grid(
            row=2,
            column=0,
            padx=20,
            pady=(0, 20),
            sticky="nsew",
        )
        self.movement_list_frame.grid_columnconfigure(0, weight=1)

    def refresh_movements(self) -> None:
        """Stok hareketlerini veritabanından yeniden yükler."""

        for widget in self.movement_list_frame.winfo_children():
            widget.destroy()

        search_text = self.search_entry.get().strip()

        try:
            movements = StockMovementService.list_movements(
                search_text
            )

        except Exception as error:
            messagebox.showerror(
                title="Stok Hareketleri Yüklenemedi",
                message=(
                    "Stok hareketleri alınırken bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not movements:
            empty_label = ctk.CTkLabel(
                self.movement_list_frame,
                text=(
                    "Aramanıza uygun stok hareketi bulunamadı."
                    if search_text
                    else "Henüz kayıtlı stok hareketi bulunmuyor."
                ),
                font=ctk.CTkFont(size=17),
                text_color=("gray40", "gray70"),
            )
            empty_label.grid(
                row=0,
                column=0,
                padx=30,
                pady=80,
            )
            return

        for row_index, movement in enumerate(movements):
            self.create_movement_card(
                row_index=row_index,
                movement=movement,
            )

    def create_movement_card(
        self,
        row_index: int,
        movement,
    ) -> None:
        """Tek stok hareketi için log kartı oluşturur."""

        movement_type = str(movement["movement_type"])

        card_color = self.get_card_color(movement_type)
        movement_text_color = self.get_text_color(movement_type)

        card = ctk.CTkFrame(
            self.movement_list_frame,
            corner_radius=12,
            fg_color=card_color,
        )
        card.grid(
            row=row_index,
            column=0,
            padx=8,
            pady=7,
            sticky="ew",
        )
        card.grid_columnconfigure(0, weight=1)

        header_frame = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        header_frame.grid(
            row=0,
            column=0,
            padx=20,
            pady=(16, 4),
            sticky="ew",
        )
        header_frame.grid_columnconfigure(0, weight=1)

        product_label = ctk.CTkLabel(
            header_frame,
            text=str(movement["product_name"]),
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
        )
        product_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        date_label = ctk.CTkLabel(
            header_frame,
            text=str(movement["created_at"]),
            font=ctk.CTkFont(size=13),
            text_color=("gray35", "gray75"),
        )
        date_label.grid(
            row=0,
            column=1,
            sticky="e",
        )

        movement_label = ctk.CTkLabel(
            card,
            text=(
                f"{StockMovementService.get_movement_label(movement_type)}"
                f"    |    Miktar: {movement['quantity']}"
            ),
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
            text_color=movement_text_color,
        )
        movement_label.grid(
            row=1,
            column=0,
            padx=20,
            pady=4,
            sticky="w",
        )

        stock_change_label = ctk.CTkLabel(
            card,
            text=(
                "Sağlam stok: "
                f"{movement['good_quantity_before']} → "
                f"{movement['good_quantity_after']}    |    "
                "Arızalı stok: "
                f"{movement['defective_quantity_before']} → "
                f"{movement['defective_quantity_after']}"
            ),
            font=ctk.CTkFont(size=14),
        )
        stock_change_label.grid(
            row=2,
            column=0,
            padx=20,
            pady=4,
            sticky="w",
        )

        person_name = str(movement["person_name"]).strip()

        person_label = ctk.CTkLabel(
            card,
            text=(
                f"İşlemi yapan personel: {person_name}"
                if person_name
                else "Personel belirtilmedi"
            ),
            font=ctk.CTkFont(size=13),
            text_color=("gray35", "gray75"),
        )
        person_label.grid(
            row=3,
            column=0,
            padx=20,
            pady=3,
            sticky="w",
        )

        description = str(movement["description"]).strip()

        if description:
            description_label = ctk.CTkLabel(
                card,
                text=f"Açıklama: {description}",
                font=ctk.CTkFont(size=13),
                text_color=("gray35", "gray75"),
                wraplength=800,
                justify="left",
            )
            description_label.grid(
                row=4,
                column=0,
                padx=20,
                pady=(3, 16),
                sticky="w",
            )

        else:
            spacer = ctk.CTkLabel(
                card,
                text="",
                height=8,
            )
            spacer.grid(
                row=4,
                column=0,
                pady=(0, 5),
            )

    @staticmethod
    def get_card_color(
        movement_type: str,
    ) -> tuple[str, str]:
        """Hareket türüne göre kart rengini döndürür."""

        if movement_type == "STOCK_IN_GOOD":
            return "#DFF2E3", "#1F4D2A"

        if movement_type in {
            "STOCK_OUT_GOOD",
            "DEFECTIVE_OUT",
        }:
            return "#F8D7DA", "#5A2328"

        if movement_type in {
            "STOCK_IN_DEFECTIVE",
            "GOOD_TO_DEFECTIVE",
            "DEFECTIVE_TO_GOOD",
        }:
            return "#FFF2C7", "#5B4A16"

        return "#E7E7E7", "#333333"

    @staticmethod
    def get_text_color(movement_type: str) -> str:
        """Hareket başlığının rengini döndürür."""

        if movement_type == "STOCK_IN_GOOD":
            return "#66BB6A"

        if movement_type in {
            "STOCK_OUT_GOOD",
            "DEFECTIVE_OUT",
        }:
            return "#EF9A9A"

        if movement_type in {
            "STOCK_IN_DEFECTIVE",
            "GOOD_TO_DEFECTIVE",
            "DEFECTIVE_TO_GOOD",
        }:
            return "#FBC02D"

        return "#BDBDBD"

    def open_new_movement(self) -> None:
        """Yeni stok hareketi penceresini tek örnek olarak açar."""

        if (
            self.stock_movement_dialog is not None
            and self.stock_movement_dialog.winfo_exists()
        ):
            self.stock_movement_dialog.lift()
            return

        self.stock_movement_dialog = StockMovementDialog(
            master=self,
            on_success=self.refresh_movements,
        )

    def clear_search(self) -> None:
        """Arama alanını temizler."""

        self.search_entry.delete(0, "end")
        self.refresh_movements()