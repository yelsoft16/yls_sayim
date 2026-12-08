import os
from collections import defaultdict

import frappe
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo

OUTPUT_PATH = "/home/frappe/frappe-bench/sites/furisan.local/private/files/mamul_disi_sifir_birim_fiyatli_stoklar.xlsx"
EXCLUDED_GROUPS = ("MAMÜL", "Finished Good")


def n(value):
    return float(value or 0)


def execute():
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
            b.projected_qty
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty > 0
          AND COALESCE(b.valuation_rate, 0) = 0
          AND i.disabled = 0
          AND i.item_group NOT IN %(excluded_groups)s
        ORDER BY i.item_group, b.item_code, b.warehouse
        """,
        {"excluded_groups": EXCLUDED_GROUPS},
        as_dict=True,
    )
    if not rows:
        frappe.throw("Mamul dışı, mevcut stoklu ve 0,00 TL değerleme oranlı kayıt bulunamadı.")

    group_stats = defaultdict(lambda: {"records": 0, "items": set(), "quantities": defaultdict(float), "value": 0.0})
    for row in rows:
        g = group_stats[row.item_group or "(Grupsuz)"]
        g["records"] += 1
        g["items"].add(row.item_code)
        g["quantities"][row.stock_uom or "Birim belirtilmemiş"] += n(row.actual_qty)
        g["value"] += n(row.stock_value)

    wb = Workbook()
    ws = wb.active
    ws.title = "Mamul Dışı 0 TL Stoklar"
    sm = wb.create_sheet("Özet")

    navy, blue, yellow, green, white = "1F4E78", "EAF3F8", "FFF2CC", "E2F0D9", "FFFFFF"
    thin = Side(style="thin", color="B7B7B7")
    medium = Side(style="medium", color=navy)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    money_fmt = '#,##0.00;[Red](#,##0.00);-'

    ws.merge_cells("A1:I1")
    ws["A1"] = "MAMUL DIŞI — 0,00 TL BİRİM FİYATLI MEVCUT STOKLAR"
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color=white)
    ws["A1"].fill = PatternFill("solid", fgColor=navy)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28
    ws.merge_cells("A2:I2")
    ws["A2"] = "Kapsam: Mevcut stok miktarı pozitif, birim değerleme oranı 0,00 TL olan ve MAMÜL grubu dışındaki ürünler. Yarı mamuller ayrıca gösterilir."
    ws["A2"].font = Font(name="Arial", size=10, italic=True, color="404040")
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 30

    headers = ["Ürün Grubu", "Ürün Kodu", "Ürün Adı", "Depo", "Stok Birimi", "Mevcut Stok", "Birim Fiyat (TL)", "Stok Değeri (TL)", "Durum"]
    head_row = 4
    for c, label in enumerate(headers, 1):
        cell = ws.cell(head_row, c, label)
        cell.font = Font(name="Arial", size=10, bold=True, color=white)
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(left=thin, right=thin, top=medium, bottom=medium)
    ws.row_dimensions[head_row].height = 31

    first = 5
    for offset, row in enumerate(rows):
        r = first + offset
        vals = [row.item_group, row.item_code, row.item_name, row.warehouse, row.stock_uom, n(row.actual_qty), n(row.valuation_rate), n(row.stock_value), "Tam 0,00 TL"]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = Font(name="Arial", size=10)
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=c in (1, 3, 4, 9))
            if offset % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=blue)
        ws.cell(r, 7).number_format = money_fmt
        ws.cell(r, 8).number_format = money_fmt

    last = first + len(rows) - 1
    if rows:
        table = Table(displayName="MamulDisiSifirFiyatliStoklar", ref=f"A{head_row}:I{last}")
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
        ws.add_table(table)
        ws.auto_filter.ref = f"A{head_row}:I{last}"
    ws.freeze_panes = "A5"
    for letter, width in {"A":22, "B":18, "C":44, "D":31, "E":14, "F":17, "G":20, "H":20, "I":17}.items():
        ws.column_dimensions[letter].width = width

    sm.merge_cells("A1:G1")
    sm["A1"] = "MAMUL DIŞI 0,00 TL BİRİM FİYATLI STOK — ÖZET"
    sm["A1"].font = Font(name="Arial", size=14, bold=True, color=white)
    sm["A1"].fill = PatternFill("solid", fgColor=navy)
    sm["A1"].alignment = Alignment(horizontal="center")
    sm.row_dimensions[1].height = 28
    sm["A3"] = "Kapsam"
    sm["B3"] = "MAMÜL hariç; pozitif mevcut stok ve tam 0,00 TL birim değerleme oranı"
    sm.merge_cells("B3:G3")
    sm["A4"] = "Depo kaydı"
    sm["B4"] = len(rows)
    sm["A5"] = "Farklı ürün"
    sm["B5"] = len({r.item_code for r in rows})
    sm["A6"] = "Mamul grubu"
    sm["B6"] = "Hariç tutuldu"
    sm["A7"] = "Toplam stok değeri"
    sm["B7"] = sum(n(r.stock_value) for r in rows)
    sm["B7"].number_format = money_fmt
    for r in range(3, 8):
        for c in range(1, 8):
            cell = sm.cell(r, c)
            cell.font = Font(name="Arial", size=10, bold=c == 1)
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.fill = PatternFill("solid", fgColor=blue if r < 7 else green)
    sm["B3"].comment = Comment("Sadece Bin.actual_qty > 0 ve Bin.valuation_rate = 0 olan stoklar alınmıştır. MAMÜL grubu kullanıcı talebiyle hariçtir.", "Hermes")

    summary_headers = ["Ürün Grubu", "Depo Kaydı", "Farklı Ürün", "Stok Birimi", "Toplam Mevcut Stok", "Toplam Stok Değeri (TL)"]
    for c, label in enumerate(summary_headers, 1):
        cell = sm.cell(10, c, label)
        cell.font = Font(name="Arial", bold=True, color=white)
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    sr = 11
    for group, stat in sorted(group_stats.items()):
        for uom, qty in sorted(stat["quantities"].items()):
            vals = [group, stat["records"], len(stat["items"]), uom, qty, stat["value"]]
            for c, val in enumerate(vals, 1):
                cell = sm.cell(sr, c, val)
                cell.font = Font(name="Arial", size=10)
                cell.border = border
                cell.alignment = Alignment(vertical="center")
                if (sr - 11) % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor=blue)
            sm.cell(sr, 5).number_format = money_fmt
            sm.cell(sr, 6).number_format = money_fmt
            sr += 1
    sm.freeze_panes = "A10"
    for col, width in {"A":22,"B":15,"C":15,"D":16,"E":22,"F":23,"G":10}.items():
        sm.column_dimensions[col].width = width

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    wb.save(OUTPUT_PATH)
    print(f"DOSYA: {OUTPUT_PATH}")
    print(f"KAYIT: {len(rows)}")
    print(f"URUN: {len({r.item_code for r in rows})}")
    print(f"STOK_DEGERI: {sum(n(r.stock_value) for r in rows):.2f}")
    for group, stat in sorted(group_stats.items()):
        unit_text = "; ".join(f"{uom}={qty:.2f}" for uom, qty in sorted(stat['quantities'].items()))
        print(f"GRUP|{group}|{stat['records']}|{len(stat['items'])}|{unit_text}")
    return {"path": OUTPUT_PATH, "kayit": len(rows), "urun": len({r.item_code for r in rows}), "stok_degeri": sum(n(r.stock_value) for r in rows)}
