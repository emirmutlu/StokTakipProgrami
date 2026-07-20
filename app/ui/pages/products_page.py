from functools import partial
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image, ImageOps

from app.services.product_service import ProductService
from app.ui.dialogs.product_detail_dialog import (
    ProductDetailDialog,
)
from app.ui.dialogs.product_dialog import ProductDialog


class ProductsPage(ctk.CTkFrame):
    """Resimli ürün listesi ve ürün yönetimi ekranı."""

    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color="transparent",
        )

        self.product_images: list[ctk.CTkImage] = []
        self.product_dialog: ProductDialog | None = None
        self.product_detail_dialog: ProductDetailDialog | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.create_header()
        self.create_product_list()
        self.refresh_products()

    def create_header(self) -> None:
        """Arama ve ürün ekleme alanını oluşturur."""

        header_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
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
            placeholder_text="Ürün adı veya açıklama ara",
        )
        self.search_entry.grid(
            row=0,
            column=0,
            padx=(0, 8),
            sticky="ew",
        )

        self.search_entry.bind(
            "<Return>",
            lambda _event: self.refresh_products(),
        )

        search_button = ctk.CTkButton(
            header_frame,
            text="Ara",
            width=90,
            height=42,
            command=self.refresh_products,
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
            text="Yeni Ürün Ekle",
            width=150,
            height=42,
            command=self.open_add_product,
        )
        add_button.grid(
            row=0,
            column=3,
            padx=(10, 0),
        )

    def create_product_list(self) -> None:
        """Kaydırılabilir ürün listesini oluşturur."""

        self.product_list_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=12,
        )
        self.product_list_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=(5, 20),
            sticky="nsew",
        )
        self.product_list_frame.grid_columnconfigure(0, weight=1)

    def refresh_products(self) -> None:
        """Ürün listesini veritabanından yeniden yükler."""

        for widget in self.product_list_frame.winfo_children():
            widget.destroy()

        self.product_images.clear()

        search_text = self.search_entry.get().strip()

        try:
            products = ProductService.list_products(search_text)

        except Exception as error:
            messagebox.showerror(
                title="Ürünler Yüklenemedi",
                message=(
                    "Ürün listesi alınırken bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not products:
            empty_label = ctk.CTkLabel(
                self.product_list_frame,
                text=(
                    "Aramanıza uygun ürün bulunamadı."
                    if search_text
                    else "Henüz kayıtlı ürün bulunmuyor."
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

        for row_index, product in enumerate(products):
            self.create_product_card(
                row_index=row_index,
                product=product,
            )

    def create_product_card(
        self,
        row_index: int,
        product,
    ) -> None:
        """Tek ürün için liste kartı oluşturur."""

        card = ctk.CTkFrame(
            self.product_list_frame,
            height=180,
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
        card.grid_columnconfigure(1, weight=1)

        image_path = ProductService.get_absolute_image_path(
            product["image_path"]
        )

        if image_path is not None:
            try:
                with Image.open(image_path) as opened_image:
                    image = ImageOps.exif_transpose(opened_image)
                    image = image.convert("RGB")

                    image.thumbnail(
                        (115, 115),
                        Image.Resampling.LANCZOS,
                    )

                    thumbnail = image.copy()

                product_image = ctk.CTkImage(
                    light_image=thumbnail,
                    dark_image=thumbnail,
                    size=thumbnail.size,
                )

                self.product_images.append(product_image)

                image_label = ctk.CTkLabel(
                    card,
                    text="",
                    image=product_image,
                    width=125,
                    height=125,
                )

            except Exception:
                image_label = self.create_empty_image_label(card)

        else:
            image_label = self.create_empty_image_label(card)

        image_label.grid(
            row=0,
            column=0,
            rowspan=3,
            padx=16,
            pady=20,
        )

        name_label = ctk.CTkLabel(
            card,
            text=str(product["name"]),
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
        )
        name_label.grid(
            row=0,
            column=1,
            padx=8,
            pady=(22, 4),
            sticky="w",
        )

        description = str(product["description"]).strip()

        description_label = ctk.CTkLabel(
            card,
            text=(
                description
                if description
                else "Açıklama bulunmuyor"
            ),
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
            anchor="w",
            justify="left",
            wraplength=480,
        )
        description_label.grid(
            row=1,
            column=1,
            padx=8,
            pady=2,
            sticky="ew",
        )

        quantity_frame = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        quantity_frame.grid(
            row=2,
            column=1,
            padx=8,
            pady=(4, 20),
            sticky="w",
        )

        good_label = ctk.CTkLabel(
            quantity_frame,
            text=f"Sağlam: {product['good_quantity']}",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            text_color="#66BB6A",
        )
        good_label.grid(
            row=0,
            column=0,
            padx=(0, 20),
        )

        defective_label = ctk.CTkLabel(
            quantity_frame,
            text=f"Arızalı: {product['defective_quantity']}",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            text_color="#FBC02D",
        )
        defective_label.grid(
            row=0,
            column=1,
            padx=(0, 20),
        )

        total_label = ctk.CTkLabel(
            quantity_frame,
            text=f"Toplam: {product['total_quantity']}",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        total_label.grid(
            row=0,
            column=2,
        )

        action_frame = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        action_frame.grid(
            row=0,
            column=2,
            rowspan=3,
            padx=18,
            pady=16,
        )

        product_id = int(product["id"])
        product_name = str(product["name"])
        good_quantity = int(product["good_quantity"])
        defective_quantity = int(product["defective_quantity"])

        detail_button = ctk.CTkButton(
            action_frame,
            text="Detay ve Loglar",
            width=130,
            height=36,
            command=partial(
                self.open_product_detail,
                product_id,
            ),
        )
        detail_button.grid(
            row=0,
            column=0,
            pady=(0, 7),
        )

        edit_button = ctk.CTkButton(
            action_frame,
            text="Düzenle",
            width=130,
            height=36,
            fg_color="#4F6F9F",
            hover_color="#3E5A82",
            command=partial(
                self.open_edit_product,
                product_id,
            ),
        )
        edit_button.grid(
            row=1,
            column=0,
            pady=(0, 7),
        )

        delete_button = ctk.CTkButton(
            action_frame,
            text="Ürünü Sil",
            width=130,
            height=36,
            fg_color="#B64646",
            hover_color="#923838",
            command=partial(
                self.delete_product,
                product_id,
                product_name,
                good_quantity,
                defective_quantity,
            ),
        )
        delete_button.grid(
            row=2,
            column=0,
        )

    @staticmethod
    def create_empty_image_label(master) -> ctk.CTkLabel:
        """Görseli olmayan ürünler için boş alan oluşturur."""

        return ctk.CTkLabel(
            master,
            text="Görsel\nYok",
            width=125,
            height=125,
            corner_radius=10,
            fg_color=("gray78", "gray28"),
            text_color=("gray35", "gray70"),
        )

    def open_add_product(self) -> None:
        """Yeni ürün ekleme penceresini tek örnek olarak açar."""

        if (
            self.product_dialog is not None
            and self.product_dialog.winfo_exists()
        ):
            self.product_dialog.lift()
            return

        self.product_dialog = ProductDialog(
            master=self,
            on_success=self.refresh_products,
        )

    def open_product_detail(self, product_id: int) -> None:
        """Ürün detay ve log penceresini tek örnek olarak açar."""

        if (
            self.product_detail_dialog is not None
            and self.product_detail_dialog.winfo_exists()
        ):
            self.product_detail_dialog.lift()
            return

        self.product_detail_dialog = ProductDetailDialog(
            master=self,
            product_id=product_id,
        )

    def open_edit_product(self, product_id: int) -> None:
        """Ürün düzenleme penceresini tek örnek olarak açar."""

        if (
            self.product_dialog is not None
            and self.product_dialog.winfo_exists()
        ):
            self.product_dialog.lift()
            return

        self.product_dialog = ProductDialog(
            master=self,
            product_id=product_id,
            on_success=self.refresh_products,
        )

    def delete_product(
        self,
        product_id: int,
        product_name: str,
        good_quantity: int,
        defective_quantity: int,
    ) -> None:
        """Ürünü onay aldıktan sonra aktif listeden kaldırır."""

        confirmed = messagebox.askyesno(
            title="Ürünü Sil",
            message=(
                f"'{product_name}' ürününü silmek istediğinize "
                "emin misiniz?\n\n"
                f"Sağlam adet: {good_quantity}\n"
                f"Arızalı adet: {defective_quantity}\n\n"
                "Ürün listeden kaldırılacaktır. Ürüne ait eski "
                "stok hareketleri ve log kayıtları silinmeyecektir."
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            success, message = ProductService.archive_product(
                product_id
            )

        except Exception as error:
            messagebox.showerror(
                title="Ürün Silinemedi",
                message=(
                    "Ürün silinirken beklenmeyen bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not success:
            messagebox.showerror(
                title="Ürün Silinemedi",
                message=message,
                parent=self,
            )
            return

        messagebox.showinfo(
            title="Ürün Silindi",
            message=message,
            parent=self,
        )

        self.refresh_products()

    def clear_search(self) -> None:
        """Arama kutusunu temizler."""

        self.search_entry.delete(0, "end")
        self.refresh_products()