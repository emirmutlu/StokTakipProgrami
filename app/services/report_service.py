import calendar
import os
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image as PillowImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as ReportLabImage,
    LongTable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.database.database import Database
from app.services.stock_movement_service import (
    StockMovementService,
)
from app.utils.paths import APP_ROOT


class ReportService:
    """Stok raporu hazırlama ve dışa aktarma işlemlerini yönetir."""

    PERIOD_TYPES = {
        "Günlük",
        "Haftalık",
        "Aylık",
        "Yıllık",
        "Özel Tarih Aralığı",
    }

    @classmethod
    def calculate_date_range(
        cls,
        period_type: str,
        reference_date_text: str,
        custom_start_text: str,
        custom_end_text: str,
    ) -> tuple[date, date, str]:
        """Seçilen rapor türüne göre başlangıç ve bitiş tarihini hesaplar."""

        if period_type not in cls.PERIOD_TYPES:
            raise ValueError("Geçerli bir rapor dönemi seçilmelidir.")

        if period_type == "Özel Tarih Aralığı":
            start_date = cls._parse_date(
                custom_start_text,
                "Başlangıç tarihi",
            )

            end_date = cls._parse_date(
                custom_end_text,
                "Bitiş tarihi",
            )

            if start_date > end_date:
                raise ValueError(
                    "Başlangıç tarihi bitiş tarihinden sonra olamaz."
                )

            period_text = (
                f"Özel Tarih Aralığı: "
                f"{cls.format_date(start_date)} - "
                f"{cls.format_date(end_date)}"
            )

            return start_date, end_date, period_text

        reference_date = cls._parse_date(
            reference_date_text,
            "Referans tarihi",
        )

        if period_type == "Günlük":
            start_date = reference_date
            end_date = reference_date

        elif period_type == "Haftalık":
            start_date = reference_date - timedelta(
                days=reference_date.weekday()
            )
            end_date = start_date + timedelta(days=6)

        elif period_type == "Aylık":
            start_date = reference_date.replace(day=1)

            last_day = calendar.monthrange(
                reference_date.year,
                reference_date.month,
            )[1]

            end_date = reference_date.replace(day=last_day)

        else:
            start_date = date(
                reference_date.year,
                1,
                1,
            )
            end_date = date(
                reference_date.year,
                12,
                31,
            )

        period_text = (
            f"{period_type}: "
            f"{cls.format_date(start_date)} - "
            f"{cls.format_date(end_date)}"
        )

        return start_date, end_date, period_text

    @classmethod
    def build_report(
        cls,
        start_date: date,
        end_date: date,
        period_text: str,
    ) -> dict:
        """Belirtilen tarih aralığı için ürün özetini ve logları hazırlar."""

        start_datetime = f"{start_date.isoformat()} 00:00:00"
        end_datetime = f"{end_date.isoformat()} 23:59:59"

        with Database.connection() as connection:
            products = connection.execute(
                """
                SELECT
                    id,
                    name,
                    description,
                    image_path,
                    good_quantity,
                    defective_quantity,
                    is_active,
                    created_at,
                    updated_at
                FROM products
                WHERE datetime(created_at) <= datetime(?)
                ORDER BY name COLLATE NOCASE
                """,
                (end_datetime,),
            ).fetchall()

            personnel_rows = connection.execute(
                """
                SELECT
                    id,
                    full_name,
                    is_active,
                    created_at,
                    updated_at
                FROM personnel
                ORDER BY full_name COLLATE NOCASE
                """
            ).fetchall()

            movements_before_period = connection.execute(
                """
                SELECT
                    id,
                    product_id,
                    movement_type,
                    quantity,
                    good_quantity_before,
                    good_quantity_after,
                    defective_quantity_before,
                    defective_quantity_after,
                    person_name,
                    description,
                    created_at
                FROM stock_movements
                WHERE datetime(created_at) < datetime(?)
                ORDER BY
                    product_id,
                    datetime(created_at) DESC,
                    id DESC
                """,
                (start_datetime,),
            ).fetchall()

            period_movements = connection.execute(
                """
                SELECT
                    stock_movements.id,
                    stock_movements.product_id,
                    stock_movements.personnel_id,
                    stock_movements.movement_type,
                    stock_movements.quantity,
                    stock_movements.good_quantity_before,
                    stock_movements.good_quantity_after,
                    stock_movements.defective_quantity_before,
                    stock_movements.defective_quantity_after,
                    stock_movements.person_name,
                    stock_movements.description,
                    stock_movements.created_at,
                    products.name AS product_name
                FROM stock_movements
                INNER JOIN products
                    ON products.id = stock_movements.product_id
                WHERE datetime(stock_movements.created_at)
                    BETWEEN datetime(?) AND datetime(?)
                ORDER BY
                    datetime(stock_movements.created_at),
                    stock_movements.id
                """,
                (
                    start_datetime,
                    end_datetime,
                ),
            ).fetchall()

        latest_before_by_product: dict[int, object] = {}

        for movement in movements_before_period:
            product_id = int(movement["product_id"])

            if product_id not in latest_before_by_product:
                latest_before_by_product[product_id] = movement

        movements_by_product: dict[int, list] = defaultdict(list)

        for movement in period_movements:
            movements_by_product[
                int(movement["product_id"])
            ].append(movement)

        product_summaries: list[dict] = []

        for product in products:
            product_id = int(product["id"])
            product_movements = movements_by_product.get(
                product_id,
                [],
            )

            is_active = bool(product["is_active"])

            # Silinmiş ürünler yalnızca bu dönemde hareketleri varsa
            # raporda gösterilir.
            if not is_active and not product_movements:
                continue

            latest_before = latest_before_by_product.get(
                product_id
            )

            if latest_before is not None:
                start_good = int(
                    latest_before["good_quantity_after"]
                )
                start_defective = int(
                    latest_before["defective_quantity_after"]
                )

            elif product_movements:
                first_movement = product_movements[0]

                start_good = int(
                    first_movement["good_quantity_before"]
                )
                start_defective = int(
                    first_movement["defective_quantity_before"]
                )

            else:
                start_good = 0
                start_defective = 0

            if product_movements:
                last_movement = product_movements[-1]

                end_good = int(
                    last_movement["good_quantity_after"]
                )
                end_defective = int(
                    last_movement["defective_quantity_after"]
                )

            else:
                end_good = start_good
                end_defective = start_defective

            movement_totals = {
                "good_in": 0,
                "defective_in": 0,
                "good_out": 0,
                "good_to_defective": 0,
                "defective_to_good": 0,
                "defective_out": 0,
            }

            for movement in product_movements:
                movement_type = str(
                    movement["movement_type"]
                )
                quantity = int(movement["quantity"])

                if movement_type == "STOCK_IN_GOOD":
                    movement_totals["good_in"] += quantity

                elif movement_type == "STOCK_IN_DEFECTIVE":
                    movement_totals["defective_in"] += quantity

                elif movement_type == "STOCK_OUT_GOOD":
                    movement_totals["good_out"] += quantity

                elif movement_type == "GOOD_TO_DEFECTIVE":
                    movement_totals[
                        "good_to_defective"
                    ] += quantity

                elif movement_type == "DEFECTIVE_TO_GOOD":
                    movement_totals[
                        "defective_to_good"
                    ] += quantity

                elif movement_type == "DEFECTIVE_OUT":
                    movement_totals["defective_out"] += quantity

            product_summaries.append(
                {
                    "id": product_id,
                    "name": str(product["name"]),
                    "description": str(product["description"]),
                    "image_path": product["image_path"],
                    "is_active": is_active,
                    "start_good": start_good,
                    "start_defective": start_defective,
                    "good_in": movement_totals["good_in"],
                    "defective_in": movement_totals[
                        "defective_in"
                    ],
                    "good_out": movement_totals["good_out"],
                    "good_to_defective": movement_totals[
                        "good_to_defective"
                    ],
                    "defective_to_good": movement_totals[
                        "defective_to_good"
                    ],
                    "defective_out": movement_totals[
                        "defective_out"
                    ],
                    "end_good": end_good,
                    "end_defective": end_defective,
                    "end_total": end_good + end_defective,
                    "movement_count": len(product_movements),
                }
            )

        movement_records: list[dict] = []

        for movement in reversed(period_movements):
            movement_type = str(movement["movement_type"])

            movement_records.append(
                {
                    "id": int(movement["id"]),
                    "product_id": int(movement["product_id"]),
                    "personnel_id": (
                        int(movement["personnel_id"])
                        if movement["personnel_id"] is not None
                        else None
                    ),
                    "product_name": str(
                        movement["product_name"]
                    ),
                    "movement_type": movement_type,
                    "movement_label": (
                        StockMovementService.get_movement_label(
                            movement_type
                        )
                    ),
                    "quantity": int(movement["quantity"]),
                    "good_before": int(
                        movement["good_quantity_before"]
                    ),
                    "good_after": int(
                        movement["good_quantity_after"]
                    ),
                    "defective_before": int(
                        movement[
                            "defective_quantity_before"
                        ]
                    ),
                    "defective_after": int(
                        movement[
                            "defective_quantity_after"
                        ]
                    ),
                    "person_name": str(
                        movement["person_name"]
                    ).strip(),
                    "description": str(
                        movement["description"]
                    ).strip(),
                    "created_at": str(movement["created_at"]),
                }
            )

        personnel_matrix = cls._build_personnel_product_matrix(
            personnel_rows=personnel_rows,
            product_summaries=product_summaries,
            period_movements=period_movements,
        )

        totals = {
            "product_count": len(product_summaries),
            "movement_count": len(movement_records),
            "start_good": sum(
                product["start_good"]
                for product in product_summaries
            ),
            "start_defective": sum(
                product["start_defective"]
                for product in product_summaries
            ),
            "good_in": sum(
                product["good_in"]
                for product in product_summaries
            ),
            "defective_in": sum(
                product["defective_in"]
                for product in product_summaries
            ),
            "good_out": sum(
                product["good_out"]
                for product in product_summaries
            ),
            "good_to_defective": sum(
                product["good_to_defective"]
                for product in product_summaries
            ),
            "defective_to_good": sum(
                product["defective_to_good"]
                for product in product_summaries
            ),
            "defective_out": sum(
                product["defective_out"]
                for product in product_summaries
            ),
            "end_good": sum(
                product["end_good"]
                for product in product_summaries
            ),
            "end_defective": sum(
                product["end_defective"]
                for product in product_summaries
            ),
        }

        totals["end_total"] = (
            totals["end_good"]
            + totals["end_defective"]
        )

        return {
            "start_date": start_date,
            "end_date": end_date,
            "period_text": period_text,
            "generated_at": datetime.now(),
            "products": product_summaries,
            "movements": movement_records,
            "personnel_matrix": personnel_matrix,
            "totals": totals,
        }

    @staticmethod
    def _build_personnel_product_matrix(
        personnel_rows,
        product_summaries: list[dict],
        period_movements,
    ) -> dict:
        """
        Personel bazında yalnızca sağlam stok giriş ve çıkışlarını toplar.

        Arızalı stok hareketleri ve sağlam/arızalı dönüşümleri bu tabloya
        özellikle dahil edilmez.
        """

        products = [
            {
                "id": int(product["id"]),
                "name": str(product["name"]),
            }
            for product in product_summaries
        ]
        product_ids = {
            product["id"]
            for product in products
        }

        def empty_values() -> dict[int, dict[str, int]]:
            return {
                product["id"]: {
                    "in": 0,
                    "out": 0,
                }
                for product in products
            }

        rows_by_key: dict[tuple[str, object], dict] = {}
        personnel_by_id: dict[int, object] = {}

        for personnel in personnel_rows:
            personnel_id = int(personnel["id"])
            personnel_by_id[personnel_id] = personnel

            if not bool(personnel["is_active"]):
                continue

            rows_by_key[("id", personnel_id)] = {
                "personnel_id": personnel_id,
                "person_name": str(personnel["full_name"]),
                "is_active": True,
                "values": empty_values(),
                "total_in": 0,
                "total_out": 0,
            }

        for movement in period_movements:
            movement_type = str(movement["movement_type"])

            if movement_type not in {
                "STOCK_IN_GOOD",
                "STOCK_OUT_GOOD",
            }:
                continue

            product_id = int(movement["product_id"])

            if product_id not in product_ids:
                continue

            raw_personnel_id = movement["personnel_id"]
            person_name = str(movement["person_name"]).strip()

            if raw_personnel_id is not None:
                personnel_id = int(raw_personnel_id)
                key = ("id", personnel_id)
                personnel = personnel_by_id.get(personnel_id)

                if personnel is not None:
                    display_name = (
                        person_name
                        or str(personnel["full_name"])
                    )
                    is_active = bool(personnel["is_active"])
                else:
                    display_name = person_name or f"Personel #{personnel_id}"
                    is_active = False

            elif person_name:
                personnel_id = None
                key = ("legacy", person_name.casefold())
                display_name = person_name
                is_active = False

            else:
                # Ürün oluşturulurken personel seçilmeden oluşan ilk stok
                # kayıtları personel performans tablosuna dahil edilmez.
                continue

            if key not in rows_by_key:
                rows_by_key[key] = {
                    "personnel_id": personnel_id,
                    "person_name": display_name,
                    "is_active": is_active,
                    "values": empty_values(),
                    "total_in": 0,
                    "total_out": 0,
                }

            row = rows_by_key[key]
            quantity = int(movement["quantity"])

            if movement_type == "STOCK_IN_GOOD":
                row["values"][product_id]["in"] += quantity
                row["total_in"] += quantity
            else:
                row["values"][product_id]["out"] += quantity
                row["total_out"] += quantity

        rows = sorted(
            rows_by_key.values(),
            key=lambda row: row["person_name"].casefold(),
        )

        totals_by_product = {
            product["id"]: {
                "in": sum(
                    row["values"][product["id"]]["in"]
                    for row in rows
                ),
                "out": sum(
                    row["values"][product["id"]]["out"]
                    for row in rows
                ),
            }
            for product in products
        }

        return {
            "products": products,
            "rows": rows,
            "totals_by_product": totals_by_product,
            "grand_total_in": sum(row["total_in"] for row in rows),
            "grand_total_out": sum(row["total_out"] for row in rows),
        }

    @classmethod
    def export_excel(
        cls,
        report_data: dict,
        file_path: str | Path,
    ) -> Path:
        """Raporu iki sayfalı Excel dosyası olarak oluşturur."""

        destination = Path(file_path)
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        workbook = Workbook()

        summary_sheet = workbook.active
        summary_sheet.title = "Ürün Özeti"
        summary_sheet.sheet_view.showGridLines = False

        detail_sheet = workbook.create_sheet(
            "Stok Hareketleri"
        )
        detail_sheet.sheet_view.showGridLines = False

        title_fill = PatternFill(
            fill_type="solid",
            fgColor="1F4E78",
        )
        header_fill = PatternFill(
            fill_type="solid",
            fgColor="D9EAF7",
        )
        green_fill = PatternFill(
            fill_type="solid",
            fgColor="E2F0D9",
        )
        yellow_fill = PatternFill(
            fill_type="solid",
            fgColor="FFF2CC",
        )
        red_fill = PatternFill(
            fill_type="solid",
            fgColor="F4CCCC",
        )
        total_fill = PatternFill(
            fill_type="solid",
            fgColor="D9D9D9",
        )

        thin_border = Border(
            left=Side(style="thin", color="B7B7B7"),
            right=Side(style="thin", color="B7B7B7"),
            top=Side(style="thin", color="B7B7B7"),
            bottom=Side(style="thin", color="B7B7B7"),
        )

        summary_sheet.merge_cells("A1:O1")
        summary_title = summary_sheet["A1"]
        summary_title.value = "STOK TAKİP RAPORU"
        summary_title.fill = title_fill
        summary_title.font = Font(
            bold=True,
            color="FFFFFF",
            size=18,
        )
        summary_title.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )
        summary_sheet.row_dimensions[1].height = 30

        summary_sheet.merge_cells("A2:O2")
        summary_sheet["A2"] = report_data["period_text"]
        summary_sheet["A2"].font = Font(
            bold=True,
            size=12,
        )
        summary_sheet["A2"].alignment = Alignment(
            horizontal="center",
        )

        summary_sheet.merge_cells("A3:O3")
        summary_sheet["A3"] = (
            "Rapor oluşturma zamanı: "
            f"{report_data['generated_at']:%d.%m.%Y %H:%M}"
        )
        summary_sheet["A3"].alignment = Alignment(
            horizontal="center",
        )

        totals = report_data["totals"]

        kpi_values = [
            ("Ürün Sayısı", totals["product_count"]),
            ("İşlem Sayısı", totals["movement_count"]),
            ("Dönem Sonu Sağlam", totals["end_good"]),
            ("Dönem Sonu Arızalı", totals["end_defective"]),
        ]

        kpi_ranges = [
            ("A5:C5", "A6:C6"),
            ("D5:F5", "D6:F6"),
            ("G5:I5", "G6:I6"),
            ("J5:L5", "J6:L6"),
        ]

        for (
            title,
            value,
        ), (
            title_range,
            value_range,
        ) in zip(
            kpi_values,
            kpi_ranges,
            strict=True,
        ):
            summary_sheet.merge_cells(title_range)
            summary_sheet.merge_cells(value_range)

            title_cell = summary_sheet[
                title_range.split(":")[0]
            ]
            value_cell = summary_sheet[
                value_range.split(":")[0]
            ]

            title_cell.value = title
            value_cell.value = value

            title_cell.fill = header_fill
            title_cell.font = Font(bold=True)
            title_cell.alignment = Alignment(
                horizontal="center",
            )

            value_cell.font = Font(
                bold=True,
                size=16,
            )
            value_cell.alignment = Alignment(
                horizontal="center",
            )

        headers = [
            "Görsel",
            "Ürün",
            "Durum",
            "Dönem Başı Sağlam",
            "Dönem Başı Arızalı",
            "Sağlam Giriş",
            "Arızalı Giriş",
            "Sağlam Çıkış",
            "Sağlamdan Arızalıya",
            "Arızalıdan Sağlama",
            "Arızalı Çıkış",
            "Dönem Sonu Sağlam",
            "Dönem Sonu Arızalı",
            "Dönem Sonu Toplam",
            "İşlem Sayısı",
        ]

        header_row = 8

        for column_index, header in enumerate(
            headers,
            start=1,
        ):
            cell = summary_sheet.cell(
                row=header_row,
                column=column_index,
                value=header,
            )
            cell.fill = header_fill
            cell.font = Font(bold=True)
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True,
            )
            cell.border = thin_border

        summary_sheet.row_dimensions[header_row].height = 42

        first_data_row = header_row + 1

        for row_index, product in enumerate(
            report_data["products"],
            start=first_data_row,
        ):
            image_path = cls.get_absolute_image_path(
                product["image_path"]
            )

            if image_path is not None:
                try:
                    excel_image = ExcelImage(
                        str(image_path)
                    )
                    excel_image.width = 55
                    excel_image.height = 55

                    summary_sheet.add_image(
                        excel_image,
                        f"A{row_index}",
                    )

                except Exception:
                    summary_sheet.cell(
                        row=row_index,
                        column=1,
                        value="Görsel açılamadı",
                    )

            else:
                summary_sheet.cell(
                    row=row_index,
                    column=1,
                    value="-",
                )

            row_values = [
                product["name"],
                (
                    "Aktif"
                    if product["is_active"]
                    else "Silinmiş"
                ),
                product["start_good"],
                product["start_defective"],
                product["good_in"],
                product["defective_in"],
                product["good_out"],
                product["good_to_defective"],
                product["defective_to_good"],
                product["defective_out"],
                product["end_good"],
                product["end_defective"],
                product["end_total"],
                product["movement_count"],
            ]

            for offset, value in enumerate(
                row_values,
                start=2,
            ):
                cell = summary_sheet.cell(
                    row=row_index,
                    column=offset,
                    value=value,
                )
                cell.border = thin_border
                cell.alignment = Alignment(
                    horizontal=(
                        "left"
                        if offset == 2
                        else "center"
                    ),
                    vertical="center",
                    wrap_text=True,
                )

            summary_sheet.cell(
                row=row_index,
                column=1,
            ).border = thin_border
            summary_sheet.cell(
                row=row_index,
                column=1,
            ).alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

            summary_sheet.cell(
                row=row_index,
                column=6,
            ).fill = green_fill

            summary_sheet.cell(
                row=row_index,
                column=7,
            ).fill = yellow_fill

            summary_sheet.cell(
                row=row_index,
                column=8,
            ).fill = red_fill

            summary_sheet.cell(
                row=row_index,
                column=9,
            ).fill = yellow_fill

            summary_sheet.cell(
                row=row_index,
                column=10,
            ).fill = yellow_fill

            summary_sheet.cell(
                row=row_index,
                column=11,
            ).fill = red_fill

            summary_sheet.cell(
                row=row_index,
                column=12,
            ).fill = green_fill

            summary_sheet.cell(
                row=row_index,
                column=13,
            ).fill = yellow_fill

            summary_sheet.row_dimensions[row_index].height = 48

        total_row = (
            first_data_row
            + len(report_data["products"])
        )

        summary_sheet.cell(
            row=total_row,
            column=1,
            value="TOPLAM",
        )

        total_values = {
            4: totals["start_good"],
            5: totals["start_defective"],
            6: totals["good_in"],
            7: totals["defective_in"],
            8: totals["good_out"],
            9: totals["good_to_defective"],
            10: totals["defective_to_good"],
            11: totals["defective_out"],
            12: totals["end_good"],
            13: totals["end_defective"],
            14: totals["end_total"],
            15: totals["movement_count"],
        }

        for column_index in range(1, 16):
            cell = summary_sheet.cell(
                row=total_row,
                column=column_index,
            )
            cell.fill = total_fill
            cell.font = Font(bold=True)
            cell.border = thin_border
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

        for column_index, value in total_values.items():
            summary_sheet.cell(
                row=total_row,
                column=column_index,
                value=value,
            )

        summary_sheet.freeze_panes = "A9"
        summary_sheet.auto_filter.ref = (
            f"A{header_row}:O"
            f"{max(header_row, total_row - 1)}"
        )

        summary_widths = {
            "A": 11,
            "B": 28,
            "C": 12,
            "D": 15,
            "E": 15,
            "F": 13,
            "G": 13,
            "H": 13,
            "I": 17,
            "J": 17,
            "K": 13,
            "L": 15,
            "M": 15,
            "N": 15,
            "O": 12,
        }

        for column_letter, width in summary_widths.items():
            summary_sheet.column_dimensions[
                column_letter
            ].width = width

        cls._write_personnel_matrix_excel(
            sheet=summary_sheet,
            report_data=report_data,
            title_fill=title_fill,
            header_fill=header_fill,
            green_fill=green_fill,
            red_fill=red_fill,
            total_fill=total_fill,
            thin_border=thin_border,
        )

        summary_sheet.sheet_view.zoomScale = 70
        summary_sheet.page_setup.orientation = "landscape"
        summary_sheet.page_setup.fitToWidth = 1
        summary_sheet.sheet_properties.pageSetUpPr.fitToPage = True

        detail_sheet.merge_cells("A1:K1")
        detail_title = detail_sheet["A1"]
        detail_title.value = "DETAYLI STOK HAREKETLERİ"
        detail_title.fill = title_fill
        detail_title.font = Font(
            bold=True,
            color="FFFFFF",
            size=18,
        )
        detail_title.alignment = Alignment(
            horizontal="center",
        )
        detail_sheet.row_dimensions[1].height = 30

        detail_sheet.merge_cells("A2:K2")
        detail_sheet["A2"] = report_data["period_text"]
        detail_sheet["A2"].font = Font(bold=True)
        detail_sheet["A2"].alignment = Alignment(
            horizontal="center",
        )

        detail_headers = [
            "Tarih ve Saat",
            "Ürün",
            "İşlem Türü",
            "Miktar",
            "İşlemi Yapan Personel",
            "Sağlam Önce",
            "Sağlam Sonra",
            "Arızalı Önce",
            "Arızalı Sonra",
            "Açıklama",
            "Hareket Kodu",
        ]

        detail_header_row = 4

        for column_index, header in enumerate(
            detail_headers,
            start=1,
        ):
            cell = detail_sheet.cell(
                row=detail_header_row,
                column=column_index,
                value=header,
            )
            cell.fill = header_fill
            cell.font = Font(bold=True)
            cell.border = thin_border
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True,
            )

        detail_sheet.row_dimensions[
            detail_header_row
        ].height = 36

        for row_index, movement in enumerate(
            report_data["movements"],
            start=detail_header_row + 1,
        ):
            created_at = cls.parse_datetime(
                movement["created_at"]
            )

            values = [
                created_at,
                movement["product_name"],
                movement["movement_label"],
                movement["quantity"],
                movement["person_name"] or "-",
                movement["good_before"],
                movement["good_after"],
                movement["defective_before"],
                movement["defective_after"],
                movement["description"] or "-",
                movement["movement_type"],
            ]

            for column_index, value in enumerate(
                values,
                start=1,
            ):
                cell = detail_sheet.cell(
                    row=row_index,
                    column=column_index,
                    value=value,
                )
                cell.border = thin_border
                cell.alignment = Alignment(
                    horizontal=(
                        "left"
                        if column_index in {2, 3, 5, 10}
                        else "center"
                    ),
                    vertical="top",
                    wrap_text=True,
                )

            detail_sheet.cell(
                row=row_index,
                column=1,
            ).number_format = "dd.mm.yyyy hh:mm"

            movement_fill = cls.get_excel_movement_fill(
                movement["movement_type"],
                green_fill=green_fill,
                yellow_fill=yellow_fill,
                red_fill=red_fill,
                default_fill=total_fill,
            )

            for column_index in range(1, 12):
                detail_sheet.cell(
                    row=row_index,
                    column=column_index,
                ).fill = movement_fill

            detail_sheet.row_dimensions[row_index].height = 34

        detail_sheet.freeze_panes = "A5"

        last_detail_row = max(
            detail_header_row,
            detail_header_row
            + len(report_data["movements"]),
        )

        detail_sheet.auto_filter.ref = (
            f"A{detail_header_row}:K{last_detail_row}"
        )

        detail_widths = {
            "A": 18,
            "B": 28,
            "C": 31,
            "D": 10,
            "E": 24,
            "F": 13,
            "G": 13,
            "H": 13,
            "I": 13,
            "J": 45,
            "K": 24,
        }

        for column_letter, width in detail_widths.items():
            detail_sheet.column_dimensions[
                column_letter
            ].width = width

        detail_sheet.page_setup.orientation = "landscape"
        detail_sheet.page_setup.fitToWidth = 1
        detail_sheet.sheet_properties.pageSetUpPr.fitToPage = True

        workbook.save(destination)

        return destination

    @staticmethod
    def _write_personnel_matrix_excel(
        sheet,
        report_data: dict,
        title_fill: PatternFill,
        header_fill: PatternFill,
        green_fill: PatternFill,
        red_fill: PatternFill,
        total_fill: PatternFill,
        thin_border: Border,
    ) -> None:
        """Personel bazlı sağlam giriş/çıkış tablosunu ana tablonun sağına yazar."""

        matrix = report_data.get("personnel_matrix", {})
        products = matrix.get("products", [])
        personnel_rows = matrix.get("rows", [])

        start_column = 17  # Q sütunu
        title_row = 5
        product_header_row = 8
        subheader_row = 9
        first_data_row = 10

        matrix_column_count = 1 + max(1, len(products) * 2) + 2
        end_column = start_column + matrix_column_count - 1
        start_letter = get_column_letter(start_column)
        end_letter = get_column_letter(end_column)

        sheet.merge_cells(
            start_row=title_row,
            start_column=start_column,
            end_row=title_row,
            end_column=end_column,
        )
        title_cell = sheet.cell(row=title_row, column=start_column)
        title_cell.value = "PERSONEL BAZLI SAĞLAM STOK GİRİŞ / ÇIKIŞ"
        title_cell.fill = title_fill
        title_cell.font = Font(bold=True, color="FFFFFF", size=13)
        title_cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

        sheet.merge_cells(
            start_row=title_row + 1,
            start_column=start_column,
            end_row=title_row + 1,
            end_column=end_column,
        )
        note_cell = sheet.cell(row=title_row + 1, column=start_column)
        note_cell.value = (
            "Bu tabloda yalnızca personel atanmış Sağlam Stok Girişi ve "
            "Sağlam Stok Çıkışı hareketleri yer alır."
        )
        note_cell.font = Font(italic=True, size=10)
        note_cell.alignment = Alignment(horizontal="center")

        sheet.merge_cells(
            start_row=product_header_row,
            start_column=start_column,
            end_row=subheader_row,
            end_column=start_column,
        )
        personnel_header = sheet.cell(
            row=product_header_row,
            column=start_column,
            value="Personel",
        )
        personnel_header.fill = header_fill
        personnel_header.font = Font(bold=True)
        personnel_header.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

        current_column = start_column + 1

        if products:
            for product in products:
                sheet.merge_cells(
                    start_row=product_header_row,
                    start_column=current_column,
                    end_row=product_header_row,
                    end_column=current_column + 1,
                )

                product_cell = sheet.cell(
                    row=product_header_row,
                    column=current_column,
                    value=product["name"],
                )
                product_cell.fill = header_fill
                product_cell.font = Font(bold=True)
                product_cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                    wrap_text=True,
                )

                in_cell = sheet.cell(
                    row=subheader_row,
                    column=current_column,
                    value="Giriş",
                )
                in_cell.fill = green_fill
                in_cell.font = Font(bold=True)
                in_cell.alignment = Alignment(horizontal="center")

                out_cell = sheet.cell(
                    row=subheader_row,
                    column=current_column + 1,
                    value="Çıkış",
                )
                out_cell.fill = red_fill
                out_cell.font = Font(bold=True)
                out_cell.alignment = Alignment(horizontal="center")

                current_column += 2
        else:
            sheet.merge_cells(
                start_row=product_header_row,
                start_column=current_column,
                end_row=subheader_row,
                end_column=current_column,
            )
            no_product_cell = sheet.cell(
                row=product_header_row,
                column=current_column,
                value="Ürün bulunmuyor",
            )
            no_product_cell.fill = header_fill
            no_product_cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True,
            )
            current_column += 1

        sheet.merge_cells(
            start_row=product_header_row,
            start_column=current_column,
            end_row=subheader_row,
            end_column=current_column,
        )
        total_in_header = sheet.cell(
            row=product_header_row,
            column=current_column,
            value="Toplam Giriş",
        )
        total_in_header.fill = green_fill
        total_in_header.font = Font(bold=True)
        total_in_header.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

        sheet.merge_cells(
            start_row=product_header_row,
            start_column=current_column + 1,
            end_row=subheader_row,
            end_column=current_column + 1,
        )
        total_out_header = sheet.cell(
            row=product_header_row,
            column=current_column + 1,
            value="Toplam Çıkış",
        )
        total_out_header.fill = red_fill
        total_out_header.font = Font(bold=True)
        total_out_header.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

        for row in range(product_header_row, subheader_row + 1):
            for column in range(start_column, end_column + 1):
                cell = sheet.cell(row=row, column=column)
                cell.border = thin_border

        if personnel_rows:
            for row_index, personnel in enumerate(
                personnel_rows,
                start=first_data_row,
            ):
                name_cell = sheet.cell(
                    row=row_index,
                    column=start_column,
                    value=personnel["person_name"],
                )
                name_cell.border = thin_border
                name_cell.alignment = Alignment(
                    horizontal="left",
                    vertical="center",
                )

                current_column = start_column + 1

                for product in products:
                    product_values = personnel["values"][product["id"]]

                    in_cell = sheet.cell(
                        row=row_index,
                        column=current_column,
                        value=product_values["in"],
                    )
                    in_cell.fill = green_fill
                    in_cell.border = thin_border
                    in_cell.alignment = Alignment(horizontal="center")

                    out_cell = sheet.cell(
                        row=row_index,
                        column=current_column + 1,
                        value=product_values["out"],
                    )
                    out_cell.fill = red_fill
                    out_cell.border = thin_border
                    out_cell.alignment = Alignment(horizontal="center")

                    current_column += 2

                total_in_cell = sheet.cell(
                    row=row_index,
                    column=current_column,
                    value=personnel["total_in"],
                )
                total_in_cell.fill = green_fill
                total_in_cell.font = Font(bold=True)
                total_in_cell.border = thin_border
                total_in_cell.alignment = Alignment(horizontal="center")

                total_out_cell = sheet.cell(
                    row=row_index,
                    column=current_column + 1,
                    value=personnel["total_out"],
                )
                total_out_cell.fill = red_fill
                total_out_cell.font = Font(bold=True)
                total_out_cell.border = thin_border
                total_out_cell.alignment = Alignment(horizontal="center")
        else:
            sheet.merge_cells(
                start_row=first_data_row,
                start_column=start_column,
                end_row=first_data_row,
                end_column=end_column,
            )
            empty_cell = sheet.cell(
                row=first_data_row,
                column=start_column,
                value="Kayıtlı aktif personel veya personelli stok hareketi bulunmuyor.",
            )
            empty_cell.alignment = Alignment(horizontal="center")
            empty_cell.border = thin_border

        total_row = first_data_row + max(1, len(personnel_rows))
        total_name_cell = sheet.cell(
            row=total_row,
            column=start_column,
            value="TOPLAM",
        )
        total_name_cell.font = Font(bold=True)
        total_name_cell.fill = total_fill
        total_name_cell.border = thin_border
        total_name_cell.alignment = Alignment(horizontal="center")

        current_column = start_column + 1

        for product in products:
            totals = matrix["totals_by_product"][product["id"]]

            in_cell = sheet.cell(
                row=total_row,
                column=current_column,
                value=totals["in"],
            )
            in_cell.fill = total_fill
            in_cell.font = Font(bold=True)
            in_cell.border = thin_border
            in_cell.alignment = Alignment(horizontal="center")

            out_cell = sheet.cell(
                row=total_row,
                column=current_column + 1,
                value=totals["out"],
            )
            out_cell.fill = total_fill
            out_cell.font = Font(bold=True)
            out_cell.border = thin_border
            out_cell.alignment = Alignment(horizontal="center")

            current_column += 2

        for value in (
            matrix.get("grand_total_in", 0),
            matrix.get("grand_total_out", 0),
        ):
            cell = sheet.cell(
                row=total_row,
                column=current_column,
                value=value,
            )
            cell.fill = total_fill
            cell.font = Font(bold=True)
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center")
            current_column += 1

        sheet.column_dimensions[start_letter].width = 26

        for column in range(start_column + 1, end_column + 1):
            sheet.column_dimensions[get_column_letter(column)].width = 12

        sheet.row_dimensions[product_header_row].height = 34
        sheet.row_dimensions[subheader_row].height = 24

    @classmethod
    def export_pdf(
        cls,
        report_data: dict,
        file_path: str | Path,
    ) -> Path:
        """Raporu ürün özeti ve detay logları içeren PDF olarak oluşturur."""

        destination = Path(file_path)
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        regular_font, bold_font = cls.register_pdf_fonts()

        document = SimpleDocTemplate(
            str(destination),
            pagesize=landscape(A4),
            leftMargin=12 * mm,
            rightMargin=12 * mm,
            topMargin=14 * mm,
            bottomMargin=14 * mm,
            title="Stok Takip Raporu",
            author="Stok Takip Programı",
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontName=bold_font,
            fontSize=18,
            leading=22,
            alignment=TA_CENTER,
            spaceAfter=5 * mm,
        )

        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontName=regular_font,
            fontSize=10,
            leading=13,
            alignment=TA_CENTER,
            spaceAfter=3 * mm,
        )

        heading_style = ParagraphStyle(
            "ReportHeading",
            parent=styles["Heading2"],
            fontName=bold_font,
            fontSize=13,
            leading=16,
            alignment=TA_LEFT,
            spaceBefore=3 * mm,
            spaceAfter=3 * mm,
        )

        table_text_style = ParagraphStyle(
            "TableText",
            parent=styles["Normal"],
            fontName=regular_font,
            fontSize=6.5,
            leading=8,
            alignment=TA_LEFT,
        )

        table_bold_style = ParagraphStyle(
            "TableBold",
            parent=table_text_style,
            fontName=bold_font,
        )

        elements = [
            Paragraph(
                "STOK TAKİP RAPORU",
                title_style,
            ),
            Paragraph(
                escape(report_data["period_text"]),
                subtitle_style,
            ),
            Paragraph(
                (
                    "Rapor oluşturma zamanı: "
                    f"{report_data['generated_at']:%d.%m.%Y %H:%M}"
                ),
                subtitle_style,
            ),
            Spacer(1, 2 * mm),
        ]

        totals = report_data["totals"]

        kpi_data = [
            [
                Paragraph("Ürün Sayısı", table_bold_style),
                Paragraph("İşlem Sayısı", table_bold_style),
                Paragraph(
                    "Dönem Sonu Sağlam",
                    table_bold_style,
                ),
                Paragraph(
                    "Dönem Sonu Arızalı",
                    table_bold_style,
                ),
                Paragraph(
                    "Dönem Sonu Toplam",
                    table_bold_style,
                ),
            ],
            [
                str(totals["product_count"]),
                str(totals["movement_count"]),
                str(totals["end_good"]),
                str(totals["end_defective"]),
                str(totals["end_total"]),
            ],
        ]

        kpi_table = Table(
            kpi_data,
            colWidths=[48 * mm] * 5,
        )
        kpi_table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#D9EAF7"),
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, -1),
                        regular_font,
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        bold_font,
                    ),
                    (
                        "ALIGN",
                        (0, 0),
                        (-1, -1),
                        "CENTER",
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.4,
                        colors.HexColor("#A6A6A6"),
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        5,
                    ),
                ]
            )
        )

        elements.extend(
            [
                kpi_table,
                Spacer(1, 5 * mm),
                Paragraph(
                    "Ürün Bazlı Özet",
                    heading_style,
                ),
            ]
        )

        summary_headers = [
            "Görsel",
            "Ürün",
            "Durum",
            "Baş. S.",
            "Baş. A.",
            "S. Giriş",
            "A. Giriş",
            "S. Çıkış",
            "S. -> A.",
            "A. -> S.",
            "A. Çıkış",
            "Son S.",
            "Son A.",
            "Toplam",
            "İşlem",
        ]

        summary_data = [
            [
                Paragraph(
                    escape(header),
                    table_bold_style,
                )
                for header in summary_headers
            ]
        ]

        for product in report_data["products"]:
            summary_data.append(
                [
                    cls.create_pdf_product_image(
                        product["image_path"]
                    ),
                    Paragraph(
                        escape(product["name"]),
                        table_text_style,
                    ),
                    Paragraph(
                        (
                            "Aktif"
                            if product["is_active"]
                            else "Silinmiş"
                        ),
                        table_text_style,
                    ),
                    str(product["start_good"]),
                    str(product["start_defective"]),
                    str(product["good_in"]),
                    str(product["defective_in"]),
                    str(product["good_out"]),
                    str(product["good_to_defective"]),
                    str(product["defective_to_good"]),
                    str(product["defective_out"]),
                    str(product["end_good"]),
                    str(product["end_defective"]),
                    str(product["end_total"]),
                    str(product["movement_count"]),
                ]
            )

        summary_col_widths = [
            15 * mm,
            30 * mm,
            15 * mm,
            12 * mm,
            12 * mm,
            13 * mm,
            13 * mm,
            13 * mm,
            12 * mm,
            12 * mm,
            13 * mm,
            12 * mm,
            12 * mm,
            13 * mm,
            11 * mm,
        ]

        summary_table = LongTable(
            summary_data,
            colWidths=summary_col_widths,
            repeatRows=1,
            hAlign="CENTER",
        )

        summary_style_commands = [
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#D9EAF7"),
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, -1),
                regular_font,
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                bold_font,
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                6.5,
            ),
            (
                "ALIGN",
                (2, 0),
                (-1, -1),
                "CENTER",
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE",
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.3,
                colors.HexColor("#A6A6A6"),
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                3,
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                3,
            ),
        ]

        for row_index in range(
            1,
            len(summary_data),
        ):
            background = (
                colors.HexColor("#F7F7F7")
                if row_index % 2 == 0
                else colors.white
            )

            summary_style_commands.append(
                (
                    "BACKGROUND",
                    (0, row_index),
                    (-1, row_index),
                    background,
                )
            )

        summary_table.setStyle(
            TableStyle(summary_style_commands)
        )

        elements.append(summary_table)
        elements.extend(
            cls._create_pdf_personnel_matrix_elements(
                report_data=report_data,
                heading_style=heading_style,
                table_text_style=table_text_style,
                table_bold_style=table_bold_style,
                regular_font=regular_font,
                bold_font=bold_font,
            )
        )
        elements.extend(
            [
                PageBreak(),
                Paragraph(
                    "Detaylı Stok Hareketleri",
                    heading_style,
                ),
            ]
        )

        movement_headers = [
            "Tarih",
            "Ürün",
            "İşlem",
            "Miktar",
            "İşlemi Yapan Personel",
            "Sağlam",
            "Arızalı",
            "Açıklama",
        ]

        movement_data = [
            [
                Paragraph(
                    escape(header),
                    table_bold_style,
                )
                for header in movement_headers
            ]
        ]

        for movement in report_data["movements"]:
            movement_data.append(
                [
                    Paragraph(
                        escape(
                            cls.format_datetime_text(
                                movement["created_at"]
                            )
                        ),
                        table_text_style,
                    ),
                    Paragraph(
                        escape(movement["product_name"]),
                        table_text_style,
                    ),
                    Paragraph(
                        escape(movement["movement_label"]),
                        table_text_style,
                    ),
                    str(movement["quantity"]),
                    Paragraph(
                        escape(
                            movement["person_name"] or "-"
                        ),
                        table_text_style,
                    ),
                    (
                        f"{movement['good_before']} -> "
                        f"{movement['good_after']}"
                    ),
                    (
                        f"{movement['defective_before']} -> "
                        f"{movement['defective_after']}"
                    ),
                    Paragraph(
                        escape(
                            movement["description"] or "-"
                        ),
                        table_text_style,
                    ),
                ]
            )

        if len(movement_data) == 1:
            movement_data.append(
                [
                    "",
                    Paragraph(
                        "Bu dönemde stok hareketi bulunmuyor.",
                        table_text_style,
                    ),
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                ]
            )

        movement_col_widths = [
            26 * mm,
            35 * mm,
            43 * mm,
            16 * mm,
            32 * mm,
            25 * mm,
            25 * mm,
            70 * mm,
        ]

        movement_table = LongTable(
            movement_data,
            colWidths=movement_col_widths,
            repeatRows=1,
            hAlign="CENTER",
        )

        movement_style_commands = [
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#D9EAF7"),
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, -1),
                regular_font,
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                bold_font,
            ),
            (
                "FONTSIZE",
                (0, 0),
                (-1, -1),
                7,
            ),
            (
                "ALIGN",
                (3, 0),
                (3, -1),
                "CENTER",
            ),
            (
                "ALIGN",
                (5, 0),
                (6, -1),
                "CENTER",
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP",
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.3,
                colors.HexColor("#A6A6A6"),
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                4,
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                4,
            ),
        ]

        for row_index, movement in enumerate(
            report_data["movements"],
            start=1,
        ):
            movement_style_commands.append(
                (
                    "BACKGROUND",
                    (0, row_index),
                    (-1, row_index),
                    cls.get_pdf_movement_color(
                        movement["movement_type"]
                    ),
                )
            )

        movement_table.setStyle(
            TableStyle(movement_style_commands)
        )

        elements.append(movement_table)

        def draw_footer(canvas, doc) -> None:
            canvas.saveState()
            canvas.setFont(regular_font, 8)

            canvas.drawString(
                12 * mm,
                7 * mm,
                "Stok Takip Programı",
            )

            canvas.drawRightString(
                landscape(A4)[0] - 12 * mm,
                7 * mm,
                f"Sayfa {doc.page}",
            )

            canvas.restoreState()

        document.build(
            elements,
            onFirstPage=draw_footer,
            onLaterPages=draw_footer,
        )

        return destination

    @staticmethod
    def _create_pdf_personnel_matrix_elements(
        report_data: dict,
        heading_style: ParagraphStyle,
        table_text_style: ParagraphStyle,
        table_bold_style: ParagraphStyle,
        regular_font: str,
        bold_font: str,
    ) -> list:
        """PDF içinde personel bazlı sağlam giriş/çıkış tablolarını oluşturur."""

        matrix = report_data.get("personnel_matrix", {})
        products = matrix.get("products", [])
        personnel_rows = matrix.get("rows", [])

        elements: list = [
            PageBreak(),
            Paragraph(
                "Personel Bazlı Sağlam Stok Giriş / Çıkış",
                heading_style,
            ),
            Paragraph(
                (
                    "Bu bölümde yalnızca personel atanmış Sağlam Stok Girişi ve "
                    "Sağlam Stok Çıkışı hareketleri gösterilir. "
                    "Arızalı ürün işlemleri ve personelsiz başlangıç stokları dahil edilmez."
                ),
                ParagraphStyle(
                    "PersonnelMatrixNote",
                    parent=table_text_style,
                    fontName=regular_font,
                    fontSize=8,
                    leading=10,
                    alignment=TA_LEFT,
                    spaceAfter=4 * mm,
                ),
            ),
        ]

        if not products:
            elements.append(
                Paragraph(
                    "Seçilen rapor döneminde ürün bulunmuyor.",
                    table_text_style,
                )
            )
            return elements

        product_chunk_size = 5
        product_chunks = [
            products[index:index + product_chunk_size]
            for index in range(0, len(products), product_chunk_size)
        ]

        for chunk_index, product_chunk in enumerate(product_chunks):
            if chunk_index > 0:
                elements.extend(
                    [
                        PageBreak(),
                        Paragraph(
                            "Personel Bazlı Sağlam Stok Giriş / Çıkış",
                            heading_style,
                        ),
                    ]
                )

            header_row = [
                Paragraph("Personel", table_bold_style),
            ]
            subheader_row = [""]

            for product in product_chunk:
                header_row.extend(
                    [
                        Paragraph(
                            escape(str(product["name"])),
                            table_bold_style,
                        ),
                        "",
                    ]
                )
                subheader_row.extend(
                    [
                        Paragraph("Giriş", table_bold_style),
                        Paragraph("Çıkış", table_bold_style),
                    ]
                )

            header_row.extend(
                [
                    Paragraph("Toplam Giriş", table_bold_style),
                    Paragraph("Toplam Çıkış", table_bold_style),
                ]
            )
            subheader_row.extend(["", ""])

            table_data = [header_row, subheader_row]

            if personnel_rows:
                for personnel in personnel_rows:
                    row = [
                        Paragraph(
                            escape(str(personnel["person_name"])),
                            table_text_style,
                        )
                    ]

                    for product in product_chunk:
                        values = personnel["values"][product["id"]]
                        row.extend(
                            [
                                str(values["in"]),
                                str(values["out"]),
                            ]
                        )

                    row.extend(
                        [
                            str(personnel["total_in"]),
                            str(personnel["total_out"]),
                        ]
                    )
                    table_data.append(row)
            else:
                empty_row = [
                    Paragraph(
                        "Kayıtlı aktif personel veya personelli stok hareketi bulunmuyor.",
                        table_text_style,
                    )
                ]
                empty_row.extend([""] * (len(header_row) - 1))
                table_data.append(empty_row)

            total_row = [
                Paragraph("TOPLAM", table_bold_style),
            ]

            for product in product_chunk:
                product_totals = matrix["totals_by_product"][product["id"]]
                total_row.extend(
                    [
                        str(product_totals["in"]),
                        str(product_totals["out"]),
                    ]
                )

            total_row.extend(
                [
                    str(matrix.get("grand_total_in", 0)),
                    str(matrix.get("grand_total_out", 0)),
                ]
            )
            table_data.append(total_row)

            column_widths = [45 * mm]
            column_widths.extend([18 * mm] * (len(product_chunk) * 2))
            column_widths.extend([21 * mm, 21 * mm])

            matrix_table = LongTable(
                table_data,
                colWidths=column_widths,
                repeatRows=2,
                hAlign="CENTER",
            )

            style_commands = [
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, -1),
                    regular_font,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 1),
                    bold_font,
                ),
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#D9EAF7"),
                ),
                (
                    "ALIGN",
                    (1, 0),
                    (-1, -1),
                    "CENTER",
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE",
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.HexColor("#A6A6A6"),
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    4,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    4,
                ),
                (
                    "SPAN",
                    (0, 0),
                    (0, 1),
                ),
            ]

            current_column = 1
            for _product in product_chunk:
                style_commands.extend(
                    [
                        (
                            "SPAN",
                            (current_column, 0),
                            (current_column + 1, 0),
                        ),
                        (
                            "BACKGROUND",
                            (current_column, 1),
                            (current_column, -2),
                            colors.HexColor("#E2F0D9"),
                        ),
                        (
                            "BACKGROUND",
                            (current_column + 1, 1),
                            (current_column + 1, -2),
                            colors.HexColor("#F4CCCC"),
                        ),
                    ]
                )
                current_column += 2

            style_commands.extend(
                [
                    (
                        "BACKGROUND",
                        (current_column, 0),
                        (current_column, -2),
                        colors.HexColor("#E2F0D9"),
                    ),
                    (
                        "BACKGROUND",
                        (current_column + 1, 0),
                        (current_column + 1, -2),
                        colors.HexColor("#F4CCCC"),
                    ),
                    (
                        "SPAN",
                        (current_column, 0),
                        (current_column, 1),
                    ),
                    (
                        "SPAN",
                        (current_column + 1, 0),
                        (current_column + 1, 1),
                    ),
                    (
                        "BACKGROUND",
                        (0, -1),
                        (-1, -1),
                        colors.HexColor("#D9D9D9"),
                    ),
                    (
                        "FONTNAME",
                        (0, -1),
                        (-1, -1),
                        bold_font,
                    ),
                ]
            )

            if not personnel_rows:
                style_commands.append(
                    (
                        "SPAN",
                        (0, 2),
                        (-1, 2),
                    )
                )

            matrix_table.setStyle(TableStyle(style_commands))
            elements.append(matrix_table)

        return elements

    @staticmethod
    def _parse_date(
        date_text: str,
        field_name: str,
    ) -> date:
        """YYYY-AA-GG biçimindeki tarihi doğrular."""

        date_text = date_text.strip()

        if not date_text:
            raise ValueError(
                f"{field_name} boş bırakılamaz."
            )

        try:
            return datetime.strptime(
                date_text,
                "%Y-%m-%d",
            ).date()

        except ValueError as error:
            raise ValueError(
                f"{field_name} YYYY-AA-GG biçiminde olmalıdır. "
                "Örnek: 2026-07-12"
            ) from error

    @staticmethod
    def parse_datetime(
        datetime_text: str,
    ) -> datetime | str:
        """Veritabanındaki tarih metnini datetime nesnesine çevirir."""

        try:
            return datetime.strptime(
                datetime_text,
                "%Y-%m-%d %H:%M:%S",
            )

        except ValueError:
            return datetime_text

    @classmethod
    def format_datetime_text(
        cls,
        datetime_text: str,
    ) -> str:
        """Veritabanı tarihini Türkçe rapor biçimine çevirir."""

        parsed = cls.parse_datetime(datetime_text)

        if isinstance(parsed, datetime):
            return parsed.strftime("%d.%m.%Y %H:%M")

        return str(parsed)

    @staticmethod
    def format_date(value: date) -> str:
        """Tarihi GG.AA.YYYY biçimine çevirir."""

        return value.strftime("%d.%m.%Y")

    @staticmethod
    def get_absolute_image_path(
        relative_image_path: str | None,
    ) -> Path | None:
        """Ürün görselinin tam dosya yolunu döndürür."""

        if not relative_image_path:
            return None

        image_path = (
            APP_ROOT / relative_image_path
        ).resolve()

        if not image_path.exists():
            return None

        return image_path

    @classmethod
    def create_pdf_product_image(
        cls,
        relative_image_path: str | None,
    ):
        """PDF tablosu için küçük ürün görseli oluşturur."""

        image_path = cls.get_absolute_image_path(
            relative_image_path
        )

        if image_path is None:
            return "-"

        try:
            with PillowImage.open(image_path) as image:
                width, height = image.size

            maximum_width = 12 * mm
            maximum_height = 12 * mm

            ratio = min(
                maximum_width / width,
                maximum_height / height,
            )

            return ReportLabImage(
                str(image_path),
                width=width * ratio,
                height=height * ratio,
            )

        except Exception:
            return "-"

    @staticmethod
    def get_excel_movement_fill(
        movement_type: str,
        green_fill: PatternFill,
        yellow_fill: PatternFill,
        red_fill: PatternFill,
        default_fill: PatternFill,
    ) -> PatternFill:
        """Stok hareketi türüne göre Excel satır rengini döndürür."""

        if movement_type == "STOCK_IN_GOOD":
            return green_fill

        if movement_type in {
            "STOCK_OUT_GOOD",
            "DEFECTIVE_OUT",
        }:
            return red_fill

        if movement_type in {
            "STOCK_IN_DEFECTIVE",
            "GOOD_TO_DEFECTIVE",
            "DEFECTIVE_TO_GOOD",
        }:
            return yellow_fill

        return default_fill

    @staticmethod
    def get_pdf_movement_color(
        movement_type: str,
    ):
        """Stok hareketi türüne göre PDF satır rengini döndürür."""

        if movement_type == "STOCK_IN_GOOD":
            return colors.HexColor("#E2F0D9")

        if movement_type in {
            "STOCK_OUT_GOOD",
            "DEFECTIVE_OUT",
        }:
            return colors.HexColor("#F4CCCC")

        if movement_type in {
            "STOCK_IN_DEFECTIVE",
            "GOOD_TO_DEFECTIVE",
            "DEFECTIVE_TO_GOOD",
        }:
            return colors.HexColor("#FFF2CC")

        return colors.HexColor("#EEEEEE")

    @staticmethod
    def register_pdf_fonts() -> tuple[str, str]:
        """Windows üzerindeki Türkçe destekli fontları ReportLab'e tanıtır."""

        regular_name = "StockReportRegular"
        bold_name = "StockReportBold"

        registered_fonts = pdfmetrics.getRegisteredFontNames()

        if (
            regular_name in registered_fonts
            and bold_name in registered_fonts
        ):
            return regular_name, bold_name

        windows_directory = Path(
            os.environ.get(
                "WINDIR",
                r"C:\Windows",
            )
        )

        font_directory = (
            windows_directory / "Fonts"
        )

        font_candidates = [
            (
                font_directory / "arial.ttf",
                font_directory / "arialbd.ttf",
            ),
            (
                font_directory / "calibri.ttf",
                font_directory / "calibrib.ttf",
            ),
            (
                font_directory / "segoeui.ttf",
                font_directory / "segoeuib.ttf",
            ),
        ]

        for regular_path, bold_path in font_candidates:
            if not regular_path.exists():
                continue

            pdfmetrics.registerFont(
                TTFont(
                    regular_name,
                    str(regular_path),
                )
            )

            if bold_path.exists():
                pdfmetrics.registerFont(
                    TTFont(
                        bold_name,
                        str(bold_path),
                    )
                )

            else:
                pdfmetrics.registerFont(
                    TTFont(
                        bold_name,
                        str(regular_path),
                    )
                )

            return regular_name, bold_name

        raise RuntimeError(
            "PDF oluşturmak için Türkçe destekli Windows yazı tipi "
            "bulunamadı. Arial, Calibri veya Segoe UI yazı tiplerinden "
            "en az biri bilgisayarda bulunmalıdır."
        )