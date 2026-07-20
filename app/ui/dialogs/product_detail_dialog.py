from tkinter import TclError, messagebox

import customtkinter as ctk
from PIL import Image, ImageOps

from app.services.product_service import ProductService
from app.services.stock_movement_service import (
    StockMovementService,
)


class ProductDetailDialog(ctk.CTkToplevel):
    """Ürün bilgilerini ve ürüne ait işlem geçmişini gösterir."""

    def __init__(
        self,
        master,
        product_id: int,
    ) -> None:
        super().__init__(master)

        self.product_id = product_id
        self.product_image: ctk.CTkImage | None = None
        self.is_fullscreen = False

        self.product = ProductService.get_product(product_id)

        if self.product is None:
            messagebox.showerror(
                title="Ürün Bulunamadı",
                message="Görüntülenecek ürün bulunamadı.",
                parent=master,
            )
            self.destroy()
            return

        self.title(f"Ürün Detayı - {self.product['name']}")
        self.set_initial_geometry()
        self.minsize(700, 550)
        self.resizable(True, True)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_widgets()

        self.bind(
            "<F11>",
            self.toggle_fullscreen,
        )

        self.bind(
            "<Escape>",
            self.exit_fullscreen,
        )

        self.protocol("WM_DELETE_WINDOW", self.close_dialog)
        self.after_idle(self.activate_dialog)

    def create_widgets(self) -> None:
        """Ürün bilgilerini ve logları oluşturur."""

        self.scrollable_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
        )
        self.scrollable_frame.grid(
            row=0,
            column=0,
            padx=15,
            pady=(15, 5),
            sticky="nsew",
        )
        self.scrollable_frame.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            self.scrollable_frame,
            text="Ürün Detayı ve İşlem Geçmişi",
            font=ctk.CTkFont(
                size=27,
                weight="bold",
            ),
        )
        title_label.grid(
            row=0,
            column=0,
            padx=20,
            pady=(10, 22),
        )

        summary_frame = ctk.CTkFrame(
            self.scrollable_frame,
            corner_radius=15,
        )
        summary_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=(0, 20),
            sticky="ew",
        )
        summary_frame.grid_columnconfigure(1, weight=1)

        self.create_product_image(summary_frame)
        self.create_product_information(summary_frame)

        history_title = ctk.CTkLabel(
            self.scrollable_frame,
            text="Ürün İşlem Geçmişi",
            font=ctk.CTkFont(
                size=22,
                weight="bold",
            ),
        )
        history_title.grid(
            row=2,
            column=0,
            padx=22,
            pady=(5, 12),
            sticky="w",
        )

        history_frame = ctk.CTkFrame(
            self.scrollable_frame,
            fg_color="transparent",
        )
        history_frame.grid(
            row=3,
            column=0,
            padx=15,
            pady=(0, 20),
            sticky="ew",
        )
        history_frame.grid_columnconfigure(0, weight=1)

        try:
            movements = StockMovementService.list_product_movements(
                self.product_id
            )

        except Exception as error:
            messagebox.showerror(
                title="İşlem Geçmişi Alınamadı",
                message=(
                    "Ürünün işlem geçmişi alınırken hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            movements = []

        if not movements:
            empty_label = ctk.CTkLabel(
                history_frame,
                text="Bu ürüne ait kayıtlı stok hareketi bulunmuyor.",
                font=ctk.CTkFont(size=16),
                text_color=("gray40", "gray70"),
            )
            empty_label.grid(
                row=0,
                column=0,
                padx=25,
                pady=50,
            )

        else:
            for row_index, movement in enumerate(movements):
                self.create_movement_card(
                    master=history_frame,
                    row_index=row_index,
                    movement=movement,
                )

        close_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        close_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=(5, 15),
        )

        close_button = ctk.CTkButton(
            close_frame,
            text="Kapat",
            width=180,
            height=44,
            command=self.close_dialog,
        )
        close_button.pack()

    def create_product_image(self, master) -> None:
        """Ürün görselini veya boş görsel alanını oluşturur."""

        image_path = ProductService.get_absolute_image_path(
            self.product["image_path"]
        )

        if image_path is not None:
            try:
                with Image.open(image_path) as opened_image:
                    image = ImageOps.exif_transpose(opened_image)
                    image = image.convert("RGB")

                    image.thumbnail(
                        (220, 220),
                        Image.Resampling.LANCZOS,
                    )

                    preview = image.copy()

                self.product_image = ctk.CTkImage(
                    light_image=preview,
                    dark_image=preview,
                    size=preview.size,
                )

                image_label = ctk.CTkLabel(
                    master,
                    text="",
                    image=self.product_image,
                    width=230,
                    height=230,
                )

            except Exception:
                image_label = self.create_empty_image_label(master)

        else:
            image_label = self.create_empty_image_label(master)

        image_label.grid(
            row=0,
            column=0,
            padx=25,
            pady=25,
        )

    @staticmethod
    def create_empty_image_label(master) -> ctk.CTkLabel:
        """Görseli olmayan ürün için boş alan oluşturur."""

        return ctk.CTkLabel(
            master,
            text="Ürün Görseli\nBulunmuyor",
            width=220,
            height=220,
            corner_radius=14,
            fg_color=("gray78", "gray28"),
            text_color=("gray35", "gray70"),
            font=ctk.CTkFont(size=15),
        )

    def create_product_information(self, master) -> None:
        """Ürünün adını, stoklarını ve açıklamasını gösterir."""

        info_frame = ctk.CTkFrame(
            master,
            fg_color="transparent",
        )
        info_frame.grid(
            row=0,
            column=1,
            padx=(5, 30),
            pady=25,
            sticky="nsew",
        )
        info_frame.grid_columnconfigure(0, weight=1)

        name_label = ctk.CTkLabel(
            info_frame,
            text=str(self.product["name"]),
            font=ctk.CTkFont(
                size=26,
                weight="bold",
            ),
        )
        name_label.grid(
            row=0,
            column=0,
            pady=(5, 18),
            sticky="w",
        )

        stock_frame = ctk.CTkFrame(
            info_frame,
            fg_color="transparent",
        )
        stock_frame.grid(
            row=1,
            column=0,
            pady=(0, 18),
            sticky="w",
        )

        good_label = ctk.CTkLabel(
            stock_frame,
            text=f"Sağlam Stok: {self.product['good_quantity']}",
            font=ctk.CTkFont(
                size=17,
                weight="bold",
            ),
            text_color="#66BB6A",
        )
        good_label.grid(
            row=0,
            column=0,
            padx=(0, 25),
        )

        defective_label = ctk.CTkLabel(
            stock_frame,
            text=f"Arızalı Stok: {self.product['defective_quantity']}",
            font=ctk.CTkFont(
                size=17,
                weight="bold",
            ),
            text_color="#FBC02D",
        )
        defective_label.grid(
            row=0,
            column=1,
        )

        total_quantity = (
            int(self.product["good_quantity"])
            + int(self.product["defective_quantity"])
        )

        total_label = ctk.CTkLabel(
            info_frame,
            text=f"Toplam Stok: {total_quantity}",
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        )
        total_label.grid(
            row=2,
            column=0,
            pady=(0, 18),
            sticky="w",
        )

        description_title = ctk.CTkLabel(
            info_frame,
            text="Açıklama",
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
        )
        description_title.grid(
            row=3,
            column=0,
            pady=(0, 5),
            sticky="w",
        )

        description = str(self.product["description"]).strip()

        description_label = ctk.CTkLabel(
            info_frame,
            text=(
                description
                if description
                else "Ürün açıklaması bulunmuyor."
            ),
            font=ctk.CTkFont(size=14),
            text_color=("gray35", "gray75"),
            wraplength=500,
            justify="left",
        )
        description_label.grid(
            row=4,
            column=0,
            pady=(0, 18),
            sticky="w",
        )

        date_label = ctk.CTkLabel(
            info_frame,
            text=(
                f"Oluşturulma: {self.product['created_at']}\n"
                f"Son güncelleme: {self.product['updated_at']}"
            ),
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
            justify="left",
        )
        date_label.grid(
            row=5,
            column=0,
            sticky="w",
        )

    def create_movement_card(
        self,
        master,
        row_index: int,
        movement,
    ) -> None:
        """Ürüne ait tek stok hareketi kartını oluşturur."""

        movement_type = str(movement["movement_type"])

        card = ctk.CTkFrame(
            master,
            corner_radius=12,
            fg_color=self.get_card_color(movement_type),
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
            pady=(15, 4),
            sticky="ew",
        )
        header_frame.grid_columnconfigure(0, weight=1)

        movement_label = ctk.CTkLabel(
            header_frame,
            text=StockMovementService.get_movement_label(
                movement_type
            ),
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
            text_color=self.get_text_color(movement_type),
        )
        movement_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        date_label = ctk.CTkLabel(
            header_frame,
            text=str(movement["created_at"]),
            font=ctk.CTkFont(size=12),
            text_color=("gray35", "gray75"),
        )
        date_label.grid(
            row=0,
            column=1,
            sticky="e",
        )

        quantity_label = ctk.CTkLabel(
            card,
            text=f"İşlem miktarı: {movement['quantity']}",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        quantity_label.grid(
            row=1,
            column=0,
            padx=20,
            pady=3,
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
            pady=3,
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

        description_label = ctk.CTkLabel(
            card,
            text=(
                f"Açıklama: {description}"
                if description
                else "Açıklama bulunmuyor"
            ),
            font=ctk.CTkFont(size=13),
            text_color=("gray35", "gray75"),
            wraplength=750,
            justify="left",
        )
        description_label.grid(
            row=4,
            column=0,
            padx=20,
            pady=(3, 15),
            sticky="w",
        )

    @staticmethod
    def get_card_color(
        movement_type: str,
    ) -> tuple[str, str]:
        """Hareket türüne göre açık ve koyu tema rengini döndürür."""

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

    def toggle_fullscreen(self, _event=None) -> None:
        """F11 ile gerçek tam ekranı açar veya kapatır."""

        self.is_fullscreen = not self.is_fullscreen

        self.attributes(
            "-fullscreen",
            self.is_fullscreen,
        )

    def exit_fullscreen(self, _event=None) -> None:
        """Tam ekran açıksa normal pencereye döner."""

        if not self.is_fullscreen:
            return

        self.is_fullscreen = False
        self.attributes("-fullscreen", False)

    def activate_dialog(self) -> None:
        """Pencere görünür olduğunda modal davranışı etkinleştirir."""

        if not self.winfo_exists():
            return

        try:
            self.lift()
            self.grab_set()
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

        width = min(900, max(700, screen_width - 80))
        height = min(750, max(550, screen_height - 100))

        parent_width = max(parent.winfo_width(), 1)
        parent_height = max(parent.winfo_height(), 1)

        position_x = parent.winfo_x() + (parent_width - width) // 2
        position_y = parent.winfo_y() + (parent_height - height) // 2

        position_x = max(10, min(position_x, screen_width - width - 10))
        position_y = max(10, min(position_y, screen_height - height - 50))

        self.geometry(f"{width}x{height}+{position_x}+{position_y}")
