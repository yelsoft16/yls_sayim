import os
from collections import defaultdict

import frappe
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo


OUTPUT_PATH = "/home/frappe/frappe-bench/sites/furisan.local/private/files/sifir_birim_fiyatli_stoklar.xlsx"


def num(value):
    return float(value or 0)


def execute():
    # 'Stoktaki' kapsamı: fiziksel bakiyesi pozitif olan Bin kayıtları.
    # Ekranda 0,00 TL görünebilecek her kayıt için birim değerleme oranı
    # 2 ondalıkta sıfıra yuvarlanan kayıtlar alınır; ham oran ayrıca gösterilir.
    rows = frappe.db.sql(
        """
        SELECT
            b.item_code,
            i.item_name,
            i.item_group,
            i.stock_uom,
            b.warehouse,
            b.actual_qty,
            b.valuation_rate,
            b.stock_value,
            b.projected_qty,
            CASE
                WHEN COALESCE(b.valuation_rate, 0) = 0 THEN 'Tam 0,00 TL'
                ELSE '0,00 TL görünür (2 ondalık yuvarlama)'
            END AS fiyat_durumu
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty > 0
          AND ROUND(COALESCE(b.valuation_rate, 0), 2) = 0
          AND i.disabled = 0
        ORDER BY i.item_group, b.item_code, b.warehouse
        """,
        as_dict=True,
    )

    exact_zero = [row for row in rows if num(row.valuation_rate) == 0]
    rounded_zero = [row for row in rows if num(row.valuation_rate) != 0]
    by_item = defaultdict(lambda: {"warehouses": 0, "qty": 0.0, "value": 0.0, "uom": None, "name": None, "group": None})
    for row in rows:
        data = by_item[row.item_code]
        data["warehouses"] += 1
        data["qty"] += num(row.actual_qty)
        data["value"] += num(row.stock_value)
        data["uom"] = row.stock_uom
        data["name"] = row.item_name
        data["group"] = row.item_group

    wb = Workbook()
    ws = wb.active
    ws.title = "Sıfır Fiyatlı Stoklar"
    sm = wb.create_sheet("Özet")
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"

    navy = "1F4E78"
    pale_blue = "EAF3F8"
    pale_red = "FCE4D6"
    pale_yellow = "FFF2CC"
    pale_green = "E2F0D9"
    white = "FFFFFF"
    thin = Side(style="thin", color="B7B7B7")
    medium = Side(style="medium", color=navy)
    grid = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.merge_cells("A1:J1")
    ws["A1"] = "STOKTAKİ 0,00 TL BİRİM DEĞERLİ ÜRÜNLER"
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color=white)
    ws["A1"].fill = PatternFill("solid", fgColor=navy)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells("A2:J2")
    ws["A2"] = (
        "Kaynak: ERPNext Bin tablosundaki pozitif fiziksel stok bakiyeleri. Birim değerleme oranı "
        "iki ondalıkta 0,00 TL görünen kayıtlar listelenmiştir."
    )
    ws["A2"].font = Font(name="Arial", size=10, italic=True, color="404040")
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 31

    headers = [
        "Ürün Kodu", "Ürün Adı", "Ürün Grubu", "Depo", "Stok Birimi",
        "Mevcut Stok", "Ham Birim Fiyat (TL)", "Ekran Birim Fiyatı (TL)",
        "Stok Değeri (TL)", "Fiyat Durumu",
    ]
    header_row = 4
    for col, label in enumerate(headers, 1):
        cell = ws.cell(header_row, col, label)
        cell.font = Font(name="Arial", size=10, bold=True, color=white)
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(left=thin, right=thin, top=medium, bottom=medium)
    ws.row_dimensions[header_row].height = 32

    first_data = header_row + 1
    for offset, row in enumerate(rows):
        r = first_data + offset
        values = [
            row.item_code, row.item_name, row.item_group, row.warehouse, row.stock_uom,
            num(row.actual_qty), num(row.valuation_rate), f"=ROUND(G{r},2)",
            num(row.stock_value), row.fiyat_durumu,
        ]
        for c, value in enumerate(values, 1):
            cell = ws.cell(r, c, value)
            cell.font = Font(name="Arial", size=10)
            cell.border = grid
            cell.alignment = Alignment(vertical="center", wrap_text=c in (2, 3, 4, 10))
            if offset % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=pale_blue)
        if row.fiyat_durumu != "Tam 0,00 TL":
            ws.cell(r, 10).fill = PatternFill("solid", fgColor=pale_yellow)
        for c in (6, 7, 8, 9):
            ws.cell(r, c).number_format = '#,##0.00;[Red](#,##0.00);-'

    last_data = first_data + len(rows) - 1
    total_row = last_data + 1
    ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=5)
    ws.cell(total_row, 1, "TOPLAM")
    ws.cell(total_row, 6, f"=SUM(F{first_data}:F{last_data})")
    ws.cell(total_row, 9, f"=SUM(I{first_data}:I{last_data})")
    for c in range(1, 11):
        cell = ws.cell(total_row, c)
        cell.font = Font(name="Arial", bold=True)
        cell.fill = PatternFill("solid", fgColor=pale_green)
        cell.border = Border(left=thin, right=thin, top=medium, bottom=medium)
        cell.alignment = Alignment(horizontal="right" if c in (6, 9) else "left", vertical="center")
    ws.cell(total_row, 6).number_format = '#,##0.00;[Red](#,##0.00);-'
    ws.cell(total_row, 9).number_format = '#,##0.00;[Red](#,##0.00);-'

    if rows:
        table = Table(displayName="SifirBirimFiyatliStoklar", ref=f"A{header_row}:J{last_data}")
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
        ws.add_table(table)
        ws.auto_filter.ref = f"A{header_row}:J{last_data}"
    ws.freeze_panes = f"A{first_data}"
    widths = {"A": 18, "B": 42, "C": 24, "D": 31, "E": 13, "F": 16, "G": 25, "H": 23, "I": 19, "J": 32}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    # Ürün bazında özet: workbook içindeki formüller ayrıntı sayfasına bağlıdır.
    sm.merge_cells("A1:F1")
    sm["A1"] = "SIFIR BİRİM FİYATLI STOK — ÖZET"
    sm["A1"].font = Font(name="Arial", size=14, bold=True, color=white)
    sm["A1"].fill = PatternFill("solid", fgColor=navy)
    sm["A1"].alignment = Alignment(horizontal="center")
    sm.row_dimensions[1].height = 28
    sm["A3"] = "Kapsam"
    sm["B3"] = "Pozitif stok bakiyesi; birim değerleme oranı 0,00 TL görünen Bin kayıtları"
    sm.merge_cells("B3:F3")
    sm["A4"] = "Sıfır fiyatlı depo kaydı"
    sm["B4"] = f"=COUNTA('Sıfır Fiyatlı Stoklar'!A{first_data}:A{last_data})"
    sm["A5"] = "Farklı ürün"
    sm["B5"] = len(by_item)
    sm["A6"] = "Toplam mevcut stok"
    sm["B6"] = f"='Sıfır Fiyatlı Stoklar'!F{total_row}"
    sm["A7"] = "Toplam stok değeri"
    sm["B7"] = f"='Sıfır Fiyatlı Stoklar'!I{total_row}"
    sm["A8"] = "Tam 0,00 TL kayıt"
    sm["B8"] = len(exact_zero)
    sm["A9"] = "Yuvarlamada 0,00 TL görünen kayıt"
    sm["B9"] = len(rounded_zero)
    sm["A11"] = "Ürün Bazında Özet"
    sm.merge_cells("A11:F11")
    sm["A11"].font = Font(name="Arial", size=11, bold=True, color=white)
    sm["A11"].fill = PatternFill("solid", fgColor=navy)
    product_headers = ["Ürün Kodu", "Ürün Adı", "Ürün Grubu", "Stok Birimi", "Sıfır Fiyatlı Depo", "Toplam Mevcut Stok", "Toplam Stok Değeri"]
    for c, value in enumerate(product_headers, 1):
        cell = sm.cell(12, c, value)
        cell.font = Font(name="Arial", bold=True, color=white)
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.border = grid
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    product_start = 13
    for idx, (code, d) in enumerate(sorted(by_item.items()), product_start):
        vals = [code, d["name"], d["group"], d["uom"], d["warehouses"], d["qty"], d["value"]]
        for c, value in enumerate(vals, 1):
            cell = sm.cell(idx, c, value)
            cell.font = Font(name="Arial", size=10)
            cell.border = grid
            cell.alignment = Alignment(vertical="center", wrap_text=c in (2, 3))
            if (idx - product_start) % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=pale_blue)
        sm.cell(idx, 6).number_format = '#,##0.00;[Red](#,##0.00);-'
        sm.cell(idx, 7).number_format = '#,##0.00;[Red](#,##0.00);-'

    for r in range(3, 10):
        for c in range(1, 7):
            cell = sm.cell(r, c)
            cell.font = Font(name="Arial", size=10, bold=c == 1)
            cell.border = grid
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.fill = PatternFill("solid", fgColor=pale_blue if r < 8 else pale_yellow)
    sm["B6"].number_format = '#,##0.00;[Red](#,##0.00);-'
    sm["B7"].number_format = '#,##0.00;[Red](#,##0.00);-'
    sm["B3"].comment = Comment("Değerleme oranı 2 ondalığa yuvarlandığında 0,00 TL olan ve mevcut miktarı pozitif olan kayıtlar alınmıştır.", "Hermes")
    for col, width in {"A": 19, "B": 42, "C": 24, "D": 15, "E": 20, "F": 21, "G": 22}.items():
        sm.column_dimensions[col].width = width
    sm.freeze_panes = "A12"

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    wb.save(OUTPUT_PATH)

    total_qty = sum(num(r.actual_qty) for r in rows)
    total_value = sum(num(r.stock_value) for r in rows)
    print(f"DOSYA: {OUTPUT_PATH}")
    print(f"DEPO_KAYDI: {len(rows)}")
    print(f"FARKLI_URUN: {len(by_item)}")
    print(f"TAM_SIFIR: {len(exact_zero)}")
    print(f"YUVARLAMADA_SIFIR: {len(rounded_zero)}")
    print(f"TOPLAM_MEVCT_STOK: {total_qty:.2f}")
    print(f"TOPLAM_STOK_DEGERI: {total_value:.2f}")
    for code, d in sorted(by_item.items()):
        print(f"URUN|{code}|{d['name']}|{d['uom']}|{d['warehouses']}|{d['qty']:.2f}|{d['value']:.2f}")
    return {
        "path": OUTPUT_PATH,
        "depo_kaydi": len(rows),
        "farkli_urun": len(by_item),
        "tam_sifir": len(exact_zero),
        "yuvarlamada_sifir": len(rounded_zero),
        "toplam_miktar": total_qty,
        "toplam_stok_degeri": total_value,
    }
