from collections.abc import Callable
from pathlib import Path
from tkinter import TclError, filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageOps

from app.services.product_service import ProductService


class ProductDialog(ctk.CTkToplevel):
    """Ürün ekleme ve düzenleme penceresi."""

    def __init__(
        self,
        master,
        on_success: Callable[[], None],
        product_id: int | None = None,
    ) -> None:
        super().__init__(master)

        self.product_id = product_id
        self.on_success = on_success
        self.is_fullscreen = False

        self.selected_image_path: str | None = None
        self.remove_current_image = False
        self.preview_image: ctk.CTkImage | None = None
        self.product = None

        if self.product_id is not None:
            self.product = ProductService.get_product(
                self.product_id
            )

            if self.product is None:
                messagebox.showerror(
                    title="Ürün Bulunamadı",
                    message="Düzenlenecek ürün bulunamadı.",
                    parent=master,
                )
                self.destroy()
                return

        self.title(
            "Yeni Ürün Ekle"
            if self.product_id is None
            else "Ürünü Düzenle"
        )

        # İlk görünmeden önce konumu hesaplanır. Böylece pencere sonradan
        # yer değiştirmez ve iki kez açılıyormuş gibi görünmez.
        self.set_initial_geometry()

        # Kenarlardan genişletilebilir ve Windows büyütme düğmesi aktiftir.
        self.resizable(True, True)
        self.minsize(560, 540)

        # transient kullanılmıyor.
        # Bu nedenle sağ üstteki büyütme düğmesi aktif kalır.

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_widgets()
        self.load_product_data()

        self.bind(
            "<F11>",
            self.toggle_fullscreen,
        )

        self.bind(
            "<Escape>",
            self.exit_fullscreen,
        )

        self.protocol(
            "WM_DELETE_WINDOW",
            self.close_dialog,
        )

        # Pencere görünür olduktan sonra yalnızca modal davranış etkinleştirilir.
        # Pencere gizlenip yeniden gösterilmez.
        self.after_idle(self.activate_dialog)

    def activate_dialog(self) -> None:
        """Pencere görünür olduğunda odağı ve modal davranışı etkinleştirir."""

        if not self.winfo_exists():
            return

        try:
            self.lift()
            self.grab_set()
            self.name_entry.focus_set()
        except TclError:
            # Pencere çok hızlı kapatılırsa bekleyen after_idle çağrısı
            # uygulamayı kilitlememelidir.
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

    def create_widgets(self) -> None:
        """Pencere bileşenlerini oluşturur."""

        self.container = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
        )
        self.container.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=15,
            pady=(15, 5),
        )
        self.container.grid_columnconfigure(0, weight=1)

        title_text = (
            "Yeni Ürün Oluştur"
            if self.product_id is None
            else "Ürün Bilgilerini Düzenle"
        )

        title_frame = ctk.CTkFrame(
            self.container,
            fg_color="transparent",
        )
        title_frame.grid(
            row=0,
            column=0,
            padx=20,
            pady=(10, 22),
            sticky="ew",
        )
        title_frame.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            title_frame,
            text=title_text,
            font=ctk.CTkFont(
                size=25,
                weight="bold",
            ),
        )
        title_label.grid(
            row=0,
            column=0,
        )

        name_label = ctk.CTkLabel(
            self.container,
            text="Ürün Adı",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        name_label.grid(
            row=1,
            column=0,
            padx=27,
            pady=(0, 4),
            sticky="w",
        )

        self.name_entry = ctk.CTkEntry(
            self.container,
            height=44,
            placeholder_text="Ürün adını yazın",
        )
        self.name_entry.grid(
            row=2,
            column=0,
            padx=25,
            pady=(0, 12),
            sticky="ew",
        )

        description_label = ctk.CTkLabel(
            self.container,
            text="Ürün Açıklaması",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        description_label.grid(
            row=3,
            column=0,
            padx=27,
            pady=(0, 4),
            sticky="w",
        )

        self.description_textbox = ctk.CTkTextbox(
            self.container,
            height=110,
        )
        self.description_textbox.grid(
            row=4,
            column=0,
            padx=25,
            pady=(0, 14),
            sticky="ew",
        )

        quantity_frame = ctk.CTkFrame(
            self.container,
            fg_color="transparent",
        )
        quantity_frame.grid(
            row=5,
            column=0,
            padx=25,
            pady=(0, 4),
            sticky="ew",
        )
        quantity_frame.grid_columnconfigure(0, weight=1)
        quantity_frame.grid_columnconfigure(1, weight=1)

        good_quantity_frame = ctk.CTkFrame(
            quantity_frame,
            fg_color="transparent",
        )
        good_quantity_frame.grid(
            row=0,
            column=0,
            padx=(0, 7),
            sticky="ew",
        )
        good_quantity_frame.grid_columnconfigure(0, weight=1)

        good_quantity_label = ctk.CTkLabel(
            good_quantity_frame,
            text="Sağlam Ürün Adedi",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        good_quantity_label.grid(
            row=0,
            column=0,
            pady=(0, 5),
            sticky="w",
        )

        self.good_quantity_entry = ctk.CTkEntry(
            good_quantity_frame,
            height=44,
            placeholder_text="0",
        )
        self.good_quantity_entry.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        defective_quantity_frame = ctk.CTkFrame(
            quantity_frame,
            fg_color="transparent",
        )
        defective_quantity_frame.grid(
            row=0,
            column=1,
            padx=(7, 0),
            sticky="ew",
        )
        defective_quantity_frame.grid_columnconfigure(
            0,
            weight=1,
        )

        defective_quantity_label = ctk.CTkLabel(
            defective_quantity_frame,
            text="Arızalı Ürün Adedi",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        defective_quantity_label.grid(
            row=0,
            column=0,
            pady=(0, 5),
            sticky="w",
        )

        self.defective_quantity_entry = ctk.CTkEntry(
            defective_quantity_frame,
            height=44,
            placeholder_text="0",
        )
        self.defective_quantity_entry.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.quantity_info_label = ctk.CTkLabel(
            self.container,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
            wraplength=650,
            justify="left",
        )
        self.quantity_info_label.grid(
            row=6,
            column=0,
            padx=27,
            pady=(3, 12),
            sticky="w",
        )

        image_title = ctk.CTkLabel(
            self.container,
            text="Ürün Görseli",
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        )
        image_title.grid(
            row=7,
            column=0,
            padx=25,
            pady=(8, 8),
            sticky="w",
        )

        self.image_preview_label = ctk.CTkLabel(
            self.container,
            text="Görsel seçilmedi",
            width=200,
            height=190,
            corner_radius=12,
            fg_color=("gray82", "gray25"),
        )
        self.image_preview_label.grid(
            row=8,
            column=0,
            padx=25,
            pady=8,
        )

        image_button_frame = ctk.CTkFrame(
            self.container,
            fg_color="transparent",
        )
        image_button_frame.grid(
            row=9,
            column=0,
            padx=25,
            pady=8,
        )

        select_image_button = ctk.CTkButton(
            image_button_frame,
            text="Görsel Seç",
            width=150,
            command=self.select_image,
        )
        select_image_button.grid(
            row=0,
            column=0,
            padx=5,
        )

        remove_image_button = ctk.CTkButton(
            image_button_frame,
            text="Görseli Kaldır",
            width=150,
            fg_color=("gray60", "gray35"),
            hover_color=("gray50", "gray45"),
            command=self.remove_image,
        )
        remove_image_button.grid(
            row=0,
            column=1,
            padx=5,
        )

        self.status_label = ctk.CTkLabel(
            self.container,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#E57373",
            wraplength=650,
            justify="left",
        )
        self.status_label.grid(
            row=10,
            column=0,
            padx=25,
            pady=(8, 15),
            sticky="w",
        )

        action_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        action_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=(5, 15),
        )

        cancel_button = ctk.CTkButton(
            action_frame,
            text="İptal",
            width=165,
            height=42,
            fg_color=("gray60", "gray30"),
            hover_color=("gray50", "gray40"),
            command=self.close_dialog,
        )
        cancel_button.grid(
            row=0,
            column=0,
            padx=6,
        )

        save_button = ctk.CTkButton(
            action_frame,
            text="Kaydet",
            width=165,
            height=42,
            command=self.save,
        )
        save_button.grid(
            row=0,
            column=1,
            padx=6,
        )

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

    def load_product_data(self) -> None:
        """Düzenleme sırasında kayıtlı ürün verilerini yükler."""

        if self.product is None:
            self.good_quantity_entry.insert(0, "0")
            self.defective_quantity_entry.insert(0, "0")

            self.quantity_info_label.grid_remove()

            self.name_entry.focus()
            return

        self.name_entry.insert(
            0,
            str(self.product["name"]),
        )

        self.description_textbox.insert(
            "1.0",
            str(self.product["description"]),
        )

        self.good_quantity_entry.insert(
            0,
            str(self.product["good_quantity"]),
        )

        self.defective_quantity_entry.insert(
            0,
            str(self.product["defective_quantity"]),
        )

        self.good_quantity_entry.configure(
            state="disabled"
        )
        self.defective_quantity_entry.configure(
            state="disabled"
        )

        self.quantity_info_label.configure(
            text="Stok miktarları Stok Hareketleri bölümünden değiştirilir."
        )

        image_path = ProductService.get_absolute_image_path(
            self.product["image_path"]
        )

        if image_path is not None:
            self.show_image_preview(image_path)

        self.name_entry.focus()

    def select_image(self) -> None:
        """Bilgisayardan ürün görseli seçer."""

        selected_path = filedialog.askopenfilename(
            parent=self,
            title="Ürün Görseli Seç",
            filetypes=[
                (
                    "Görsel dosyaları",
                    "*.jpg *.jpeg *.png *.webp",
                ),
                ("JPG", "*.jpg *.jpeg"),
                ("PNG", "*.png"),
                ("WEBP", "*.webp"),
            ],
        )

        if not selected_path:
            return

        self.selected_image_path = selected_path
        self.remove_current_image = False
        self.status_label.configure(text="")

        self.show_image_preview(
            Path(selected_path)
        )

    def remove_image(self) -> None:
        """Seçili veya kayıtlı ürün görselini kaldırır."""

        self.selected_image_path = None
        self.remove_current_image = True
        self.preview_image = None

        self.image_preview_label.configure(
            image=None,
            text="Görsel kaldırılacak",
        )

    def show_image_preview(
        self,
        image_path: Path,
    ) -> None:
        """Seçilen görselin ön izlemesini gösterir."""

        try:
            with Image.open(image_path) as opened_image:
                image = ImageOps.exif_transpose(
                    opened_image
                )
                image = image.convert("RGB")

                image.thumbnail(
                    (180, 180),
                    Image.Resampling.LANCZOS,
                )

                preview = image.copy()

            self.preview_image = ctk.CTkImage(
                light_image=preview,
                dark_image=preview,
                size=preview.size,
            )

            self.image_preview_label.configure(
                image=self.preview_image,
                text="",
            )

        except Exception as error:
            self.preview_image = None

            self.image_preview_label.configure(
                image=None,
                text="Görsel gösterilemedi",
            )

            self.status_label.configure(
                text=f"Görsel ön izlemesi açılamadı: {error}"
            )

    def save(self) -> None:
        """Ürün bilgilerini doğrular ve kaydeder."""

        self.status_label.configure(text="")

        name = self.name_entry.get().strip()

        description = self.description_textbox.get(
            "1.0",
            "end",
        ).strip()

        if not name:
            self.status_label.configure(
                text="Ürün adı boş bırakılamaz."
            )
            return

        try:
            if self.product_id is None:
                good_quantity = int(
                    self.good_quantity_entry.get().strip()
                )

                defective_quantity = int(
                    self.defective_quantity_entry.get().strip()
                )

                success, message = ProductService.create_product(
                    name=name,
                    description=description,
                    good_quantity=good_quantity,
                    defective_quantity=defective_quantity,
                    image_source_path=self.selected_image_path,
                )

            else:
                success, message = ProductService.update_product(
                    product_id=self.product_id,
                    name=name,
                    description=description,
                    new_image_source_path=self.selected_image_path,
                    remove_current_image=self.remove_current_image,
                )

        except ValueError:
            self.status_label.configure(
                text=(
                    "Sağlam ve arızalı adet alanlarına "
                    "yalnızca tam sayı yazılmalıdır."
                )
            )
            return

        except Exception as error:
            messagebox.showerror(
                title="Ürün Kaydedilemedi",
                message=(
                    "Ürün kaydedilirken beklenmeyen bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not success:
            self.status_label.configure(
                text=message
            )
            return

        messagebox.showinfo(
            title="İşlem Başarılı",
            message=message,
            parent=self,
        )

        self.close_dialog()
        self.on_success()

    def set_initial_geometry(self) -> None:
        """Pencerenin ilk boyutunu ve konumunu görünmeden önce belirler."""

        parent = self.master.winfo_toplevel()
        parent.update_idletasks()

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        desired_width = 680
        desired_height = 720

        width = min(
            desired_width,
            max(560, screen_width - 80),
        )

        height = min(
            desired_height,
            max(540, screen_height - 100),
        )

        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_width = max(parent.winfo_width(), 1)
        parent_height = max(parent.winfo_height(), 1)

        position_x = parent_x + (parent_width - width) // 2
        position_y = parent_y + (parent_height - height) // 2

        position_x = max(
            10,
            min(position_x, screen_width - width - 10),
        )

        position_y = max(
            10,
            min(position_y, screen_height - height - 50),
        )

        self.geometry(
            f"{width}x{height}+{position_x}+{position_y}"
        )
