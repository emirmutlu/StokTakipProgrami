import os
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.services.report_service import ReportService
from app.utils.paths import (
    EXCEL_REPORTS_DIR,
    PDF_REPORTS_DIR,
    REPORTS_DIR,
)


class ReportsPage(ctk.CTkFrame):
    """Stok raporlarını hazırlama ve dışa aktarma ekranı."""

    PERIOD_OPTIONS = [
        "Günlük",
        "Haftalık",
        "Aylık",
        "Yıllık",
        "Özel Tarih Aralığı",
    ]

    PERIOD_FILE_NAMES = {
        "Günlük": "gunluk",
        "Haftalık": "haftalik",
        "Aylık": "aylik",
        "Yıllık": "yillik",
        "Özel Tarih Aralığı": "ozel_tarih",
    }

    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color="transparent",
        )

        today = date.today()

        self.current_report: dict | None = None
        self.prepare_after_id: str | None = None

        self.period_variable = ctk.StringVar(
            value="Aylık"
        )

        self.reference_date_variable = ctk.StringVar(
            value=today.strftime("%d.%m.%Y")
        )

        self.custom_start_variable = ctk.StringVar(
            value=today.replace(day=1).strftime("%d.%m.%Y")
        )

        self.custom_end_variable = ctk.StringVar(
            value=today.strftime("%d.%m.%Y")
        )

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self.create_filter_area()
        self.create_summary_area()
        self.create_report_title()
        self.create_product_list()

        self.on_period_changed(
            selected_period=self.period_variable.get(),
            prepare_report=False,
        )

        self.after(
            100,
            self.prepare_report,
        )

    def create_filter_area(self) -> None:
        """Rapor dönemi ve çıktı butonlarını oluşturur."""

        filter_card = ctk.CTkFrame(
            self,
            corner_radius=14,
        )
        filter_card.grid(
            row=0,
            column=0,
            padx=20,
            pady=(20, 10),
            sticky="ew",
        )

        filter_card.grid_columnconfigure(0, weight=1)
        filter_card.grid_columnconfigure(1, weight=1)

        period_frame = ctk.CTkFrame(
            filter_card,
            fg_color="transparent",
        )
        period_frame.grid(
            row=0,
            column=0,
            padx=(25, 10),
            pady=(22, 10),
            sticky="ew",
        )
        period_frame.grid_columnconfigure(0, weight=1)

        period_label = ctk.CTkLabel(
            period_frame,
            text="Rapor Türü",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        period_label.grid(
            row=0,
            column=0,
            pady=(0, 5),
            sticky="w",
        )

        self.period_option_menu = ctk.CTkOptionMenu(
            period_frame,
            values=self.PERIOD_OPTIONS,
            variable=self.period_variable,
            height=42,
            command=self.on_period_changed,
        )
        self.period_option_menu.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        reference_frame = ctk.CTkFrame(
            filter_card,
            fg_color="transparent",
        )
        reference_frame.grid(
            row=0,
            column=1,
            padx=(10, 25),
            pady=(22, 10),
            sticky="ew",
        )
        reference_frame.grid_columnconfigure(0, weight=1)

        reference_label = ctk.CTkLabel(
            reference_frame,
            text="Referans Tarihi",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        reference_label.grid(
            row=0,
            column=0,
            pady=(0, 5),
            sticky="w",
        )

        self.reference_date_entry = ctk.CTkEntry(
            reference_frame,
            textvariable=self.reference_date_variable,
            height=42,
            placeholder_text="GG.AA.YYYY",
        )
        self.reference_date_entry.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.reference_date_entry.bind(
            "<Return>",
            lambda _event: self.prepare_report(),
        )

        custom_start_frame = ctk.CTkFrame(
            filter_card,
            fg_color="transparent",
        )
        custom_start_frame.grid(
            row=1,
            column=0,
            padx=(25, 10),
            pady=(5, 10),
            sticky="ew",
        )
        custom_start_frame.grid_columnconfigure(0, weight=1)

        custom_start_label = ctk.CTkLabel(
            custom_start_frame,
            text="Özel Başlangıç Tarihi",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        custom_start_label.grid(
            row=0,
            column=0,
            pady=(0, 5),
            sticky="w",
        )

        self.custom_start_entry = ctk.CTkEntry(
            custom_start_frame,
            textvariable=self.custom_start_variable,
            height=42,
            placeholder_text="GG.AA.YYYY",
        )
        self.custom_start_entry.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.custom_start_entry.bind(
            "<Return>",
            lambda _event: self.prepare_report(),
        )

        custom_end_frame = ctk.CTkFrame(
            filter_card,
            fg_color="transparent",
        )
        custom_end_frame.grid(
            row=1,
            column=1,
            padx=(10, 25),
            pady=(5, 10),
            sticky="ew",
        )
        custom_end_frame.grid_columnconfigure(0, weight=1)

        custom_end_label = ctk.CTkLabel(
            custom_end_frame,
            text="Özel Bitiş Tarihi",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        custom_end_label.grid(
            row=0,
            column=0,
            pady=(0, 5),
            sticky="w",
        )

        self.custom_end_entry = ctk.CTkEntry(
            custom_end_frame,
            textvariable=self.custom_end_variable,
            height=42,
            placeholder_text="GG.AA.YYYY",
        )
        self.custom_end_entry.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.custom_end_entry.bind(
            "<Return>",
            lambda _event: self.prepare_report(),
        )

        date_info_label = ctk.CTkLabel(
            filter_card,
            text="Tarih biçimi: GG.AA.YYYY",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
        )
        date_info_label.grid(
            row=2,
            column=0,
            columnspan=2,
            padx=25,
            pady=(0, 10),
            sticky="w",
        )

        button_frame = ctk.CTkFrame(
            filter_card,
            fg_color="transparent",
        )
        button_frame.grid(
            row=3,
            column=0,
            columnspan=2,
            padx=25,
            pady=(5, 12),
        )

        prepare_button = ctk.CTkButton(
            button_frame,
            text="Raporu Hazırla",
            width=150,
            height=42,
            command=self.prepare_report,
        )
        prepare_button.grid(
            row=0,
            column=0,
            padx=5,
            pady=5,
        )

        self.excel_button = ctk.CTkButton(
            button_frame,
            text="Excel Olarak Kaydet",
            width=170,
            height=42,
            fg_color="#3F7D44",
            hover_color="#326437",
            state="disabled",
            command=self.export_excel,
        )
        self.excel_button.grid(
            row=0,
            column=1,
            padx=5,
            pady=5,
        )

        self.pdf_button = ctk.CTkButton(
            button_frame,
            text="PDF Olarak Kaydet",
            width=170,
            height=42,
            fg_color="#B64646",
            hover_color="#923838",
            state="disabled",
            command=self.export_pdf,
        )
        self.pdf_button.grid(
            row=0,
            column=2,
            padx=5,
            pady=5,
        )

        folder_button = ctk.CTkButton(
            button_frame,
            text="Rapor Klasörünü Aç",
            width=170,
            height=42,
            fg_color=("gray55", "gray32"),
            hover_color=("gray45", "gray42"),
            command=self.open_reports_folder,
        )
        folder_button.grid(
            row=0,
            column=3,
            padx=5,
            pady=5,
        )

        self.status_label = ctk.CTkLabel(
            filter_card,
            text="",
            font=ctk.CTkFont(size=13),
            text_color="#E57373",
            wraplength=800,
        )
        self.status_label.grid(
            row=4,
            column=0,
            columnspan=2,
            padx=25,
            pady=(0, 18),
        )

    def create_summary_area(self) -> None:
        """Raporun genel özet kartlarını oluşturur."""

        self.summary_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.summary_frame.grid(
            row=1,
            column=0,
            padx=20,
            pady=5,
            sticky="ew",
        )

        for column_index in range(4):
            self.summary_frame.grid_columnconfigure(
                column_index,
                weight=1,
            )

        self.product_count_value = self.create_summary_card(
            column=0,
            title="Ürün Sayısı",
        )

        self.movement_count_value = self.create_summary_card(
            column=1,
            title="İşlem Sayısı",
        )

        self.end_good_value = self.create_summary_card(
            column=2,
            title="Dönem Sonu Sağlam",
        )

        self.end_defective_value = self.create_summary_card(
            column=3,
            title="Dönem Sonu Arızalı",
        )

    def create_summary_card(
        self,
        column: int,
        title: str,
    ) -> ctk.CTkLabel:
        """Tek bir rapor özet kartı oluşturur."""

        card = ctk.CTkFrame(
            self.summary_frame,
            height=110,
            corner_radius=12,
        )
        card.grid(
            row=0,
            column=column,
            padx=6,
            pady=5,
            sticky="nsew",
        )
        card.grid_propagate(False)
        card.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        title_label.grid(
            row=0,
            column=0,
            padx=12,
            pady=(17, 2),
        )

        value_label = ctk.CTkLabel(
            card,
            text="0",
            font=ctk.CTkFont(
                size=28,
                weight="bold",
            ),
        )
        value_label.grid(
            row=1,
            column=0,
            padx=12,
            pady=(2, 15),
        )

        return value_label

    def create_report_title(self) -> None:
        """Ürün özet listesinin başlık alanını oluşturur."""

        title_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        title_frame.grid(
            row=2,
            column=0,
            padx=24,
            pady=(10, 3),
            sticky="ew",
        )
        title_frame.grid_columnconfigure(0, weight=1)

        title_label = ctk.CTkLabel(
            title_frame,
            text="Ürün Bazlı Rapor Özeti",
            font=ctk.CTkFont(
                size=20,
                weight="bold",
            ),
        )
        title_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.report_type_label = ctk.CTkLabel(
            title_frame,
            text="",
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
        )
        self.report_type_label.grid(
            row=1,
            column=0,
            pady=(5, 0),
            sticky="w",
        )

        self.period_info_label = ctk.CTkLabel(
            title_frame,
            text="",
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
        )
        self.period_info_label.grid(
            row=2,
            column=0,
            pady=(3, 0),
            sticky="w",
        )

    def create_product_list(self) -> None:
        """Kaydırılabilir rapor ürün listesini oluşturur."""

        self.product_list_frame = ctk.CTkScrollableFrame(
            self,
            corner_radius=12,
        )
        self.product_list_frame.grid(
            row=3,
            column=0,
            padx=20,
            pady=(5, 20),
            sticky="nsew",
        )
        self.product_list_frame.grid_columnconfigure(
            0,
            weight=1,
        )

    def on_period_changed(
        self,
        selected_period: str,
        prepare_report: bool = True,
    ) -> None:
        """Rapor türü değiştiğinde alanları ve raporu günceller."""

        self.period_variable.set(selected_period)

        is_custom = (
            selected_period
            == "Özel Tarih Aralığı"
        )

        self.reference_date_entry.configure(
            state=(
                "disabled"
                if is_custom
                else "normal"
            )
        )

        custom_state = (
            "normal"
            if is_custom
            else "disabled"
        )

        self.custom_start_entry.configure(
            state=custom_state
        )

        self.custom_end_entry.configure(
            state=custom_state
        )

        if not prepare_report:
            return

        if self.prepare_after_id is not None:
            try:
                self.after_cancel(
                    self.prepare_after_id
                )
            except ValueError:
                pass

        self.prepare_after_id = self.after(
            100,
            self.prepare_report,
        )

    def prepare_report(
        self,
        show_success_message: bool = True,
    ) -> bool:
        """Seçilen tarihlere göre rapor verisini hazırlar."""

        self.prepare_after_id = None
        self.status_label.configure(text="")

        # OptionMenu değerini doğrudan okuyoruz.
        # Böylece eski Aylık seçiminin bellekte kalması önlenir.
        period_type = (
            self.period_option_menu.get().strip()
        )

        self.period_variable.set(period_type)

        try:
            reference_date_iso = self.convert_ui_date_to_iso(
                date_text=self.reference_date_variable.get(),
                field_name="Referans tarihi",
            )

            custom_start_iso = self.convert_ui_date_to_iso(
                date_text=self.custom_start_variable.get(),
                field_name="Özel başlangıç tarihi",
            )

            custom_end_iso = self.convert_ui_date_to_iso(
                date_text=self.custom_end_variable.get(),
                field_name="Özel bitiş tarihi",
            )

            (
                start_date,
                end_date,
                period_text,
            ) = ReportService.calculate_date_range(
                period_type=period_type,
                reference_date_text=reference_date_iso,
                custom_start_text=custom_start_iso,
                custom_end_text=custom_end_iso,
            )

            report_data = ReportService.build_report(
                start_date=start_date,
                end_date=end_date,
                period_text=period_text,
            )

        except ValueError as error:
            self.current_report = None

            self.excel_button.configure(
                state="disabled"
            )
            self.pdf_button.configure(
                state="disabled"
            )

            self.status_label.configure(
                text=str(error),
                text_color="#E57373",
            )
            return False

        except Exception as error:
            self.current_report = None

            self.excel_button.configure(
                state="disabled"
            )
            self.pdf_button.configure(
                state="disabled"
            )

            messagebox.showerror(
                title="Rapor Hazırlanamadı",
                message=(
                    "Rapor hazırlanırken beklenmeyen bir hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return False

        # Rapor türünü ayrıca saklıyoruz.
        # Dosya adı ve ekrandaki kontrol bilgisinde kullanılacak.
        report_data["period_type"] = period_type

        self.current_report = report_data

        self.render_report()

        self.excel_button.configure(
            state="normal"
        )
        self.pdf_button.configure(
            state="normal"
        )

        if show_success_message:
            self.status_label.configure(
                text=(
                    f"{period_type} rapor hazırlandı. "
                    f"Tarih aralığı: "
                    f"{start_date.strftime('%d.%m.%Y')} - "
                    f"{end_date.strftime('%d.%m.%Y')}. "
                    f"Bulunan işlem sayısı: "
                    f"{report_data['totals']['movement_count']}."
                ),
                text_color="#66BB6A",
            )

        return True

    def render_report(self) -> None:
        """Hazırlanan rapor özetini ekranda gösterir."""

        if self.current_report is None:
            return

        for widget in self.product_list_frame.winfo_children():
            widget.destroy()

        totals = self.current_report["totals"]

        self.product_count_value.configure(
            text=str(totals["product_count"])
        )

        self.movement_count_value.configure(
            text=str(totals["movement_count"])
        )

        self.end_good_value.configure(
            text=str(totals["end_good"])
        )

        self.end_defective_value.configure(
            text=str(totals["end_defective"])
        )

        period_type = self.current_report["period_type"]

        self.report_type_label.configure(
            text=f"Rapor türü: {period_type.upper()} RAPOR"
        )

        start_date = self.current_report["start_date"]
        end_date = self.current_report["end_date"]

        self.period_info_label.configure(
            text=(
                "Rapor tarih aralığı: "
                f"{start_date.strftime('%d.%m.%Y')} - "
                f"{end_date.strftime('%d.%m.%Y')}    |    "
                f"Bu dönemdeki işlem sayısı: "
                f"{totals['movement_count']}"
            )
        )

        products = self.current_report["products"]

        if not products:
            empty_label = ctk.CTkLabel(
                self.product_list_frame,
                text=(
                    "Seçilen tarih aralığında rapora "
                    "eklenecek ürün bulunmuyor."
                ),
                font=ctk.CTkFont(size=16),
                text_color=("gray40", "gray70"),
            )
            empty_label.grid(
                row=0,
                column=0,
                padx=30,
                pady=70,
            )
            return

        for row_index, product in enumerate(products):
            self.create_product_report_card(
                row_index=row_index,
                product=product,
            )

    def create_product_report_card(
        self,
        row_index: int,
        product: dict,
    ) -> None:
        """Tek ürünün rapor özet kartını oluşturur."""

        card = ctk.CTkFrame(
            self.product_list_frame,
            corner_radius=12,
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
            pady=(16, 5),
            sticky="ew",
        )
        header_frame.grid_columnconfigure(0, weight=1)

        name_label = ctk.CTkLabel(
            header_frame,
            text=product["name"],
            font=ctk.CTkFont(
                size=18,
                weight="bold",
            ),
        )
        name_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        status_label = ctk.CTkLabel(
            header_frame,
            text=(
                "Aktif"
                if product["is_active"]
                else "Silinmiş"
            ),
            font=ctk.CTkFont(
                size=12,
                weight="bold",
            ),
            text_color=(
                "#66BB6A"
                if product["is_active"]
                else "#EF9A9A"
            ),
        )
        status_label.grid(
            row=0,
            column=1,
            sticky="e",
        )

        start_label = ctk.CTkLabel(
            card,
            text=(
                "Dönem başı - "
                f"Sağlam: {product['start_good']}    |    "
                f"Arızalı: {product['start_defective']}"
            ),
            font=ctk.CTkFont(size=14),
        )
        start_label.grid(
            row=1,
            column=0,
            padx=20,
            pady=3,
            sticky="w",
        )

        movement_label = ctk.CTkLabel(
            card,
            text=(
                f"Sağlam giriş: {product['good_in']}    |    "
                f"Arızalı giriş: {product['defective_in']}    |    "
                f"Sağlam çıkış: {product['good_out']}\n"
                f"Sağlamdan arızalıya: "
                f"{product['good_to_defective']}    |    "
                f"Arızalıdan sağlama: "
                f"{product['defective_to_good']}    |    "
                f"Arızalı çıkış: {product['defective_out']}"
            ),
            font=ctk.CTkFont(size=13),
            text_color=("gray35", "gray75"),
            justify="left",
            wraplength=850,
        )
        movement_label.grid(
            row=2,
            column=0,
            padx=20,
            pady=5,
            sticky="w",
        )

        end_frame = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        end_frame.grid(
            row=3,
            column=0,
            padx=20,
            pady=(4, 16),
            sticky="w",
        )

        good_label = ctk.CTkLabel(
            end_frame,
            text=(
                f"Dönem sonu sağlam: "
                f"{product['end_good']}"
            ),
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
            end_frame,
            text=(
                f"Dönem sonu arızalı: "
                f"{product['end_defective']}"
            ),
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

        movement_count_label = ctk.CTkLabel(
            end_frame,
            text=(
                f"İşlem sayısı: "
                f"{product['movement_count']}"
            ),
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        )
        movement_count_label.grid(
            row=0,
            column=2,
        )

    def export_excel(self) -> None:
        """Güncel seçimle Excel raporu oluşturur."""

        # Çıktı alınmadan hemen önce rapor tekrar hazırlanır.
        # Böylece eski Aylık raporun dışa aktarılması önlenir.
        if not self.prepare_report(
            show_success_message=False
        ):
            return

        if self.current_report is None:
            return

        EXCEL_REPORTS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        default_name = self.create_default_file_name(
            extension="xlsx"
        )

        selected_path = filedialog.asksaveasfilename(
            parent=self,
            title="Excel Raporunu Kaydet",
            initialdir=str(EXCEL_REPORTS_DIR),
            initialfile=default_name,
            defaultextension=".xlsx",
            filetypes=[
                ("Excel dosyası", "*.xlsx"),
            ],
        )

        if not selected_path:
            return

        try:
            saved_path = ReportService.export_excel(
                report_data=self.current_report,
                file_path=selected_path,
            )

        except Exception as error:
            messagebox.showerror(
                title="Excel Raporu Oluşturulamadı",
                message=(
                    "Excel raporu oluşturulurken hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        self.show_export_success(
            file_path=saved_path,
            report_type="Excel",
        )

    def export_pdf(self) -> None:
        """Güncel seçimle PDF raporu oluşturur."""

        # Çıktı alınmadan hemen önce rapor tekrar hazırlanır.
        if not self.prepare_report(
            show_success_message=False
        ):
            return

        if self.current_report is None:
            return

        PDF_REPORTS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        default_name = self.create_default_file_name(
            extension="pdf"
        )

        selected_path = filedialog.asksaveasfilename(
            parent=self,
            title="PDF Raporunu Kaydet",
            initialdir=str(PDF_REPORTS_DIR),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[
                ("PDF dosyası", "*.pdf"),
            ],
        )

        if not selected_path:
            return

        try:
            saved_path = ReportService.export_pdf(
                report_data=self.current_report,
                file_path=selected_path,
            )

        except Exception as error:
            messagebox.showerror(
                title="PDF Raporu Oluşturulamadı",
                message=(
                    "PDF raporu oluşturulurken hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )
            return

        self.show_export_success(
            file_path=saved_path,
            report_type="PDF",
        )

    def create_default_file_name(
        self,
        extension: str,
    ) -> str:
        """Rapor türünü ve tarih aralığını içeren dosya adı oluşturur."""

        if self.current_report is None:
            return f"stok_raporu.{extension}"

        period_type = self.current_report[
            "period_type"
        ]

        period_file_name = self.PERIOD_FILE_NAMES.get(
            period_type,
            "rapor",
        )

        start_date = self.current_report[
            "start_date"
        ].strftime("%Y%m%d")

        end_date = self.current_report[
            "end_date"
        ].strftime("%Y%m%d")

        return (
            f"stok_raporu_{period_file_name}_"
            f"{start_date}_{end_date}.{extension}"
        )

    def show_export_success(
        self,
        file_path: Path,
        report_type: str,
    ) -> None:
        """Oluşturulan raporu açmak isteyip istemediğini sorar."""

        period_type = ""

        if self.current_report is not None:
            period_type = self.current_report[
                "period_type"
            ]

        open_file = messagebox.askyesno(
            title=f"{report_type} Raporu Oluşturuldu",
            message=(
                f"{period_type} rapor başarıyla oluşturuldu.\n\n"
                f"Dosya:\n{file_path}\n\n"
                "Dosyayı şimdi açmak ister misiniz?"
            ),
            parent=self,
        )

        if not open_file:
            return

        try:
            os.startfile(str(file_path))

        except OSError as error:
            messagebox.showerror(
                title="Dosya Açılamadı",
                message=(
                    "Rapor oluşturuldu ancak dosya açılamadı.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )

    def open_reports_folder(self) -> None:
        """Programın rapor klasörünü Windows Gezgini'nde açar."""

        REPORTS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        try:
            os.startfile(str(REPORTS_DIR))

        except OSError as error:
            messagebox.showerror(
                title="Rapor Klasörü Açılamadı",
                message=(
                    "Rapor klasörü açılırken hata oluştu.\n\n"
                    f"Hata: {error}"
                ),
                parent=self,
            )

    @staticmethod
    def convert_ui_date_to_iso(
        date_text: str,
        field_name: str,
    ) -> str:
        """
        Kullanıcının yazdığı tarihi ReportService'in kullandığı
        YYYY-AA-GG biçimine çevirir.

        Kabul edilen biçimler:
        GG.AA.YYYY
        GG/AA/YYYY
        YYYY-AA-GG
        """

        date_text = date_text.strip()

        if not date_text:
            raise ValueError(
                f"{field_name} boş bırakılamaz."
            )

        accepted_formats = [
            "%d.%m.%Y",
            "%d/%m/%Y",
            "%Y-%m-%d",
        ]

        for date_format in accepted_formats:
            try:
                parsed_date = datetime.strptime(
                    date_text,
                    date_format,
                ).date()

                return parsed_date.isoformat()

            except ValueError:
                continue

        raise ValueError(
            f"{field_name} gün.ay.yıl biçiminde olmalıdır. "
            "Örnek: 12.07.2026"
        )