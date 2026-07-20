from collections.abc import Callable
from tkinter import TclError, messagebox

import customtkinter as ctk

from app.services.personnel_service import PersonnelService
from app.services.stock_movement_service import StockMovementService


class StockMovementDialog(ctk.CTkToplevel):
    """Yeni stok hareketi oluşturma penceresi."""

    OPERATION_OPTIONS = {
        "Sağlam Stok Girişi": "STOCK_IN_GOOD",
        "Sağlam Stok Çıkışı": "STOCK_OUT_GOOD",
        "Doğrudan Arızalı Stok Girişi": "STOCK_IN_DEFECTIVE",
        "Sağlamdan Arızalıya Aktarma": "GOOD_TO_DEFECTIVE",
        "Arızalıdan Sağlama Döndürme": "DEFECTIVE_TO_GOOD",
        "Arızalı Ürünü Stoktan Çıkarma": "DEFECTIVE_OUT",
    }

    OPERATION_DESCRIPTIONS = {
        "STOCK_IN_GOOD": (
            "Girilen miktar ürünün sağlam stok miktarına eklenecektir."
        ),
        "STOCK_OUT_GOOD": (
            "Girilen miktar ürünün sağlam stok miktarından düşülecektir."
        ),
        "STOCK_IN_DEFECTIVE": (
            "Girilen miktar doğrudan arızalı stok miktarına eklenecektir."
        ),
        "GOOD_TO_DEFECTIVE": (
            "Girilen miktar sağlam stoktan düşülerek arızalı stoğa "
            "aktarılacaktır."
        ),
        "DEFECTIVE_TO_GOOD": (
            "Girilen miktar arızalı stoktan düşülerek sağlam stoğa "
            "aktarılacaktır."
        ),
        "DEFECTIVE_OUT": (
            "Girilen miktar arızalı stoktan tamamen çıkarılacaktır."
        ),
    }

    def __init__(
        self,
        master,
        on_success: Callable[[], None],
    ) -> None:
        super().__init__(master)

        self.on_success = on_success
        self.is_fullscreen = False

        self.products = StockMovementService.list_active_products()
        self.personnel = PersonnelService.list_active_personnel()

        self.product_by_name = {
            str(product["name"]): product
            for product in self.products
        }
        self.personnel_by_name = {
            str(person["full_name"]): person
            for person in self.personnel
        }

        self.title("Yeni Stok İşlemi")
        self.set_initial_geometry()
        self.resizable(True, True)
        self.minsize(600, 560)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_widgets()

        self.bind("<F11>", self.toggle_fullscreen)
        self.bind("<Escape>", self.exit_fullscreen)
        self.protocol("WM_DELETE_WINDOW", self.close_dialog)
        self.after_idle(self.activate_dialog)

        if not self.products or not self.personnel:
            self.after(150, self.show_prerequisite_warning)

    def create_widgets(self) -> None:
        """Pencere bileşenlerini oluşturur."""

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

        title_frame = ctk.CTkFrame(
            self.scrollable_frame,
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
            text="Yeni Stok İşlemi",
            font=ctk.CTkFont(size=26, weight="bold"),
        )
        title_label.grid(row=0, column=0)

        form_frame = ctk.CTkFrame(
            self.scrollable_frame,
            corner_radius=14,
        )
        form_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=(0, 20),
            sticky="ew",
        )
        form_frame.grid_columnconfigure(0, weight=1)

        product_label = self.create_field_label(form_frame, "Ürün")
        product_label.grid(
            row=0,
            column=0,
            padx=25,
            pady=(22, 5),
            sticky="w",
        )

        product_names = list(self.product_by_name.keys())
        if not product_names:
            product_names = ["Kayıtlı aktif ürün bulunmuyor"]

        self.product_variable = ctk.StringVar(value=product_names[0])
        self.product_option_menu = ctk.CTkOptionMenu(
            form_frame,
            values=product_names,
            variable=self.product_variable,
            height=42,
            command=self.on_product_changed,
        )
        self.product_option_menu.grid(
            row=1,
            column=0,
            padx=25,
            pady=(0, 12),
            sticky="ew",
        )

        stock_title = self.create_field_label(form_frame, "Mevcut Stok")
        stock_title.grid(
            row=2,
            column=0,
            padx=25,
            pady=(5, 5),
            sticky="w",
        )

        self.stock_info_label = ctk.CTkLabel(
            form_frame,
            text="Sağlam: 0    |    Arızalı: 0",
            font=ctk.CTkFont(size=15),
            justify="left",
        )
        self.stock_info_label.grid(
            row=3,
            column=0,
            padx=25,
            pady=(0, 18),
            sticky="w",
        )

        operation_label = self.create_field_label(form_frame, "İşlem Türü")
        operation_label.grid(
            row=4,
            column=0,
            padx=25,
            pady=(0, 5),
            sticky="w",
        )

        operation_names = list(self.OPERATION_OPTIONS.keys())
        self.operation_variable = ctk.StringVar(value=operation_names[0])
        self.operation_option_menu = ctk.CTkOptionMenu(
            form_frame,
            values=operation_names,
            variable=self.operation_variable,
            height=42,
            command=self.on_operation_changed,
        )
        self.operation_option_menu.grid(
            row=5,
            column=0,
            padx=25,
            pady=(0, 8),
            sticky="ew",
        )

        self.operation_info_label = ctk.CTkLabel(
            form_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray70",
            wraplength=650,
            justify="left",
        )
        self.operation_info_label.grid(
            row=6,
            column=0,
            padx=25,
            pady=(0, 15),
            sticky="w",
        )

        quantity_label = self.create_field_label(form_frame, "İşlem Miktarı")
        quantity_label.grid(
            row=7,
            column=0,
            padx=25,
            pady=(0, 5),
            sticky="w",
        )

        self.quantity_entry = ctk.CTkEntry(
            form_frame,
            height=42,
            placeholder_text="İşlem yapılacak ürün adedini yazın",
        )
        self.quantity_entry.grid(
            row=8,
            column=0,
            padx=25,
            pady=(0, 14),
            sticky="ew",
        )

        personnel_label = self.create_field_label(
            form_frame,
            "İşlemi Yapan Personel",
        )
        personnel_label.grid(
            row=9,
            column=0,
            padx=25,
            pady=(0, 5),
            sticky="w",
        )

        personnel_names = list(self.personnel_by_name.keys())
        if not personnel_names:
            personnel_names = ["Kayıtlı aktif personel bulunmuyor"]

        self.personnel_variable = ctk.StringVar(value=personnel_names[0])
        self.personnel_option_menu = ctk.CTkOptionMenu(
            form_frame,
            values=personnel_names,
            variable=self.personnel_variable,
            height=42,
        )
        self.personnel_option_menu.grid(
            row=10,
            column=0,
            padx=25,
            pady=(0, 14),
            sticky="ew",
        )

        description_label = self.create_field_label(form_frame, "Açıklama")
        description_label.grid(
            row=11,
            column=0,
            padx=25,
            pady=(0, 5),
            sticky="w",
        )

        self.description_textbox = ctk.CTkTextbox(form_frame, height=120)
        self.description_textbox.grid(
            row=12,
            column=0,
            padx=25,
            pady=(0, 15),
            sticky="ew",
        )

        self.status_label = ctk.CTkLabel(
            form_frame,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#E57373",
            wraplength=650,
            justify="left",
        )
        self.status_label.grid(
            row=13,
            column=0,
            padx=25,
            pady=(0, 20),
            sticky="w",
        )

        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=(5, 15),
        )

        cancel_button = ctk.CTkButton(
            action_frame,
            text="İptal",
            width=170,
            height=44,
            fg_color="gray30",
            hover_color="gray40",
            command=self.close_dialog,
        )
        cancel_button.grid(row=0, column=0, padx=7)

        self.save_button = ctk.CTkButton(
            action_frame,
            text="İşlemi Kaydet",
            width=170,
            height=44,
            command=self.save,
        )
        self.save_button.grid(row=0, column=1, padx=7)

        if not self.products or not self.personnel:
            self.save_button.configure(state="disabled")

        self.update_product_stock()
        self.update_operation_description()
        self.quantity_entry.focus()

    @staticmethod
    def create_field_label(master, text: str) -> ctk.CTkLabel:
        """Form alanları için standart başlık etiketi oluşturur."""

        return ctk.CTkLabel(
            master,
            text=text,
            font=ctk.CTkFont(size=14, weight="bold"),
        )

    def toggle_fullscreen(self, _event=None) -> None:
        """F11 ile gerçek tam ekranı açar veya kapatır."""

        self.is_fullscreen = not self.is_fullscreen
        self.attributes("-fullscreen", self.is_fullscreen)

    def exit_fullscreen(self, _event=None) -> None:
        """Tam ekran açıksa normal pencere görünümüne döner."""

        if not self.is_fullscreen:
            return

        self.is_fullscreen = False
        self.attributes("-fullscreen", False)

    def on_product_changed(self, _selected_value: str) -> None:
        """Ürün seçimi değiştiğinde stok bilgilerini yeniler."""

        self.update_product_stock()

    def on_operation_changed(self, _selected_value: str) -> None:
        """İşlem türü değiştiğinde açıklamayı yeniler."""

        self.update_operation_description()

    def update_product_stock(self) -> None:
        """Seçili ürünün mevcut stoklarını gösterir."""

        product = self.product_by_name.get(self.product_variable.get())

        if product is None:
            self.stock_info_label.configure(
                text="Sağlam: 0    |    Arızalı: 0"
            )
            return

        fresh_product = StockMovementService.get_product_stock(
            int(product["id"])
        )

        if fresh_product is None:
            self.stock_info_label.configure(text="Ürün bilgileri alınamadı.")
            return

        self.stock_info_label.configure(
            text=(
                f"Sağlam: {fresh_product['good_quantity']}    |    "
                f"Arızalı: {fresh_product['defective_quantity']}"
            )
        )

    def update_operation_description(self) -> None:
        """Seçili işlemin ne yapacağını açıklar."""

        operation_code = self.OPERATION_OPTIONS.get(
            self.operation_variable.get()
        )
        self.operation_info_label.configure(
            text=self.OPERATION_DESCRIPTIONS.get(operation_code, "")
        )

    def save(self) -> None:
        """Stok hareketini doğrular ve kaydeder."""

        self.status_label.configure(text="")

        if not self.products:
            self.status_label.configure(
                text="Stok işlemi yapılabilecek aktif ürün bulunmuyor."
            )
            return

        if not self.personnel:
            self.status_label.configure(
                text="Stok işlemi için önce aktif bir personel eklemelisiniz."
            )
            return

        product_name = self.product_variable.get()
        product = self.product_by_name.get(product_name)

        if product is None:
            self.status_label.configure(text="Geçerli bir ürün seçmelisiniz.")
            return

        operation_name = self.operation_variable.get()
        movement_type = self.OPERATION_OPTIONS.get(operation_name)

        if movement_type is None:
            self.status_label.configure(
                text="Geçerli bir işlem türü seçmelisiniz."
            )
            return

        try:
            quantity = int(self.quantity_entry.get().strip())
        except ValueError:
            self.status_label.configure(
                text="İşlem miktarına yalnızca tam sayı yazılmalıdır."
            )
            return

        if quantity <= 0:
            self.status_label.configure(
                text="İşlem miktarı sıfırdan büyük olmalıdır."
            )
            return

        personnel_name = self.personnel_variable.get()
        personnel = self.personnel_by_name.get(personnel_name)

        if personnel is None:
            self.status_label.configure(
                text="Geçerli bir personel seçmelisiniz."
            )
            return

        description = self.description_textbox.get("1.0", "end").strip()

        confirmed = messagebox.askyesno(
            title="Stok İşlemini Onayla",
            message=(
                f"Ürün: {product_name}\n"
                f"İşlem: {operation_name}\n"
                f"Miktar: {quantity}\n"
                f"İşlemi yapan personel: {personnel_name}\n\n"
                "Bu işlemi kaydetmek istediğinize emin misiniz?"
            ),
            parent=self,
        )

        if not confirmed:
            return

        try:
            success, message = StockMovementService.create_movement(
                product_id=int(product["id"]),
                movement_type=movement_type,
                quantity=quantity,
                personnel_id=int(personnel["id"]),
                description=description,
            )
        except Exception as error:
            messagebox.showerror(
                title="Stok İşlemi Kaydedilemedi",
                message=(
                    "Stok işlemi sırasında beklenmeyen bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        if not success:
            self.status_label.configure(text=message)
            self.update_product_stock()
            return

        messagebox.showinfo(
            title="İşlem Başarılı",
            message=message,
            parent=self,
        )
        self.close_dialog()
        self.on_success()

    def show_prerequisite_warning(self) -> None:
        """Ürün veya personel yoksa kullanıcıyı bilgilendirir."""

        missing_items = []

        if not self.products:
            missing_items.append("en az bir aktif ürün")

        if not self.personnel:
            missing_items.append("en az bir aktif personel")

        messagebox.showwarning(
            title="Eksik Kayıt",
            message=(
                "Stok işlemi yapabilmek için önce "
                + " ve ".join(missing_items)
                + " oluşturmalısınız."
            ),
            parent=self,
        )
        self.close_dialog()

    def activate_dialog(self) -> None:
        """Pencere görünür olduğunda modal davranışı etkinleştirir."""

        if not self.winfo_exists():
            return

        try:
            self.lift()
            self.grab_set()
            self.quantity_entry.focus_set()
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

        width = min(720, max(600, screen_width - 80))
        height = min(740, max(560, screen_height - 100))

        parent_width = max(parent.winfo_width(), 1)
        parent_height = max(parent.winfo_height(), 1)

        position_x = parent.winfo_x() + (parent_width - width) // 2
        position_y = parent.winfo_y() + (parent_height - height) // 2

        position_x = max(10, min(position_x, screen_width - width - 10))
        position_y = max(10, min(position_y, screen_height - height - 50))

        self.geometry(f"{width}x{height}+{position_x}+{position_y}")
