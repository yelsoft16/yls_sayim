import os
from datetime import datetime

import frappe
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo


OUTPUT_PATH = "/home/frappe/frappe-bench/sites/furisan.local/private/files/aep_anadolu_etap_visne_faturalari_kdv_dahil.xlsx"
SUPPLIERS = ("SA 0077", "SA 0131")
ITEM_CODE = "HMV 0002"


def money(value):
    return float(value or 0)


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date AS fatura_tarihi,
            pi.name AS alis_faturasi,
            pi.bill_no AS tedarikci_fatura_no,
            COALESCE(NULLIF(pi.supplier_name, ''), pi.supplier) AS tedarikci,
            pii.item_code,
            pii.item_name,
            pii.stock_qty AS kg,
            pii.rate AS birim_fiyat,
            pii.amount AS mal_bedeli,
            pii.purchase_receipt AS alis_irsaliyesi,
            pi.status AS durum
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pi.docstatus = 1
          AND pi.supplier IN %(suppliers)s
          AND pii.item_code = %(item_code)s
        ORDER BY pi.posting_date, pi.name, pii.idx
        """,
        {"suppliers": SUPPLIERS, "item_code": ITEM_CODE},
        as_dict=True,
    )

    if not rows:
        frappe.throw("AEP Anadolu Etap için onaylı sapsız vişne faturası bulunamadı.")

    wb = Workbook()
    ws = wb.active
    ws.title = "Faturalar"
    summary = wb.create_sheet("Özet")
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    wb.calculation.calcMode = "auto"

    navy = "1F4E78"
    blue = "D9EAF7"
    light_blue = "EAF3F8"
    gold = "FFF2CC"
    total_fill = "D9EAD3"
    white = "FFFFFF"
    black = "000000"
    thin_gray = Side(style="thin", color="B7B7B7")
    medium_blue = Side(style="medium", color=navy)
    border = Border(left=thin_gray, right=thin_gray, top=thin_gray, bottom=thin_gray)

    # Faturalar sheet
    ws.merge_cells("A1:K1")
    ws["A1"] = "AEP ANADOLU ETAP — SAPSIZ VİŞNE FATURALARI (KDV DAHİL)"
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color=white)
    ws["A1"].fill = PatternFill("solid", fgColor=navy)
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells("A2:K2")
    ws["A2"] = (
        "Kaynak: Onaylı Purchase Invoice satırları. SA 0077 AEP Anadolu Etap Penkon Gıda ve Tarım "
        "ile 01.07.2026 tarihli SA 0131 Anadolu Etap Penkon Gıda ve İçecek faturası dahildir."
    )
    ws["A2"].font = Font(name="Arial", size=10, italic=True, color="404040")
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 32

    ws["A4"] = "KDV Oranı"
    ws["B4"] = 0.01
    ws["B4"].number_format = "0%"
    ws["A4"].font = Font(name="Arial", bold=True)
    ws["B4"].font = Font(name="Arial", bold=True, color="0000FF")
    ws["B4"].fill = PatternFill("solid", fgColor=gold)
    ws["B4"].comment = Comment("KDV oranı kullanıcı talebine göre %1 olarak uygulanmıştır.", "Hermes")
    ws["A4"].border = ws["B4"].border = border

    headers = [
        "Fatura Tarihi", "Alış Faturası", "Tedarikçi Fatura No", "Tedarikçi",
        "Ürün Kodu - Ürün Adı", "KG", "Birim Fiyat (TL/kg)", "Mal Bedeli (TL)",
        "KDV Oranı", "KDV Tutarı (TL)", "KDV Dahil Toplam (TL)", "Alış İrsaliyesi", "Durum",
    ]
    header_row = 6
    for col, header in enumerate(headers, 1):
        cell = ws.cell(header_row, col, header)
        cell.font = Font(name="Arial", bold=True, color=white)
        cell.fill = PatternFill("solid", fgColor=navy)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(top=medium_blue, bottom=medium_blue, left=thin_gray, right=thin_gray)
    ws.row_dimensions[header_row].height = 34

    first_data_row = header_row + 1
    for offset, row in enumerate(rows):
        excel_row = first_data_row + offset
        values = [
            row.fatura_tarihi,
            row.alis_faturasi,
            row.tedarikci_fatura_no or "-",
            row.tedarikci,
            f"{row.item_code} - {row.item_name}",
            money(row.kg),
            money(row.birim_fiyat),
            money(row.mal_bedeli),
            "=$B$4",
            f"=H{excel_row}*I{excel_row}",
            f"=H{excel_row}+J{excel_row}",
            row.alis_irsaliyesi or "-",
            row.durum or "-",
        ]
        for col, value in enumerate(values, 1):
            cell = ws.cell(excel_row, col, value)
            cell.font = Font(name="Arial", size=10, color=black)
            cell.border = border
            cell.fill = PatternFill("solid", fgColor=light_blue if offset % 2 == 0 else white)
            cell.alignment = Alignment(vertical="center", wrap_text=col in (4, 5))
        ws.cell(excel_row, 1).number_format = "dd.mm.yyyy"
        for col in (6, 7, 8, 10, 11):
            ws.cell(excel_row, col).number_format = '#,##0.00;[Red](#,##0.00);-'
        ws.cell(excel_row, 9).number_format = "0%"

    last_data_row = first_data_row + len(rows) - 1
    total_row = last_data_row + 1
    ws.cell(total_row, 1, "TOPLAM")
    ws.merge_cells(start_row=total_row, start_column=1, end_row=total_row, end_column=5)
    ws.cell(total_row, 6, f"=SUM(F{first_data_row}:F{last_data_row})")
    ws.cell(total_row, 8, f"=SUM(H{first_data_row}:H{last_data_row})")
    ws.cell(total_row, 10, f"=SUM(J{first_data_row}:J{last_data_row})")
    ws.cell(total_row, 11, f"=SUM(K{first_data_row}:K{last_data_row})")
    for col in range(1, 14):
        cell = ws.cell(total_row, col)
        cell.font = Font(name="Arial", bold=True)
        cell.fill = PatternFill("solid", fgColor=total_fill)
        cell.border = Border(top=medium_blue, bottom=medium_blue, left=thin_gray, right=thin_gray)
        cell.alignment = Alignment(vertical="center", horizontal="right" if col in (6, 8, 10, 11) else "left")
    for col in (6, 8, 10, 11):
        ws.cell(total_row, col).number_format = '#,##0.00;[Red](#,##0.00);-'
    ws.row_dimensions[total_row].height = 23

    data_ref = f"A{header_row}:M{last_data_row}"
    tab = Table(displayName="AEPSapsizVisneFaturalari", ref=data_ref)
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
    ws.add_table(tab)
    ws.freeze_panes = f"A{first_data_row}"
    ws.auto_filter.ref = data_ref
    widths = {"A": 13, "B": 23, "C": 24, "D": 47, "E": 32, "F": 14, "G": 19, "H": 19, "I": 12, "J": 18, "K": 22, "L": 23, "M": 14}
    for letter, width in widths.items():
        ws.column_dimensions[letter].width = width

    # Özet sheet
    summary.merge_cells("A1:D1")
    summary["A1"] = "AEP ANADOLU ETAP — VİŞNE FATURA ÖZETİ"
    summary["A1"].font = Font(name="Arial", size=14, bold=True, color=white)
    summary["A1"].fill = PatternFill("solid", fgColor=navy)
    summary["A1"].alignment = Alignment(horizontal="center")
    summary.row_dimensions[1].height = 28
    summary["A3"] = "Kapsam"
    summary["B3"] = "HMV 0002 - SAPSIZ VİŞNE"
    summary["A4"] = "Fatura Adedi"
    summary["B4"] = f"=COUNTA(Faturalar!B{first_data_row}:B{last_data_row})"
    summary["A5"] = "Toplam KG"
    summary["B5"] = f"=Faturalar!F{total_row}"
    summary["A6"] = "Mal Bedeli"
    summary["B6"] = f"=Faturalar!H{total_row}"
    summary["A7"] = "KDV Oranı"
    summary["B7"] = "=Faturalar!$B$4"
    summary["A8"] = "Toplam KDV"
    summary["B8"] = f"=Faturalar!J{total_row}"
    summary["A9"] = "KDV Dahil Toplam"
    summary["B9"] = f"=Faturalar!K{total_row}"
    summary["A11"] = "Not"
    summary["B11"] = "Toplamlar formüllüdür; KDV kullanıcı talebine göre tüm mal bedellerine %1 uygulanmıştır."
    summary.merge_cells("B11:D12")
    summary["B11"].alignment = Alignment(wrap_text=True, vertical="top")
    for row_num in range(3, 12):
        for col_num in range(1, 5):
            cell = summary.cell(row_num, col_num)
            cell.font = Font(name="Arial", size=10, bold=col_num == 1)
            cell.border = border
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if row_num in (8, 9):
                cell.fill = PatternFill("solid", fgColor=total_fill)
            elif row_num in (3, 4, 5, 6, 7):
                cell.fill = PatternFill("solid", fgColor=light_blue)
    for cell_ref in ("B5", "B6", "B8", "B9"):
        summary[cell_ref].number_format = '#,##0.00;[Red](#,##0.00);-'
    summary["B7"].number_format = "0%"
    summary["B9"].font = Font(name="Arial", size=11, bold=True)
    summary.column_dimensions["A"].width = 25
    summary.column_dimensions["B"].width = 32
    summary.column_dimensions["C"].width = 20
    summary.column_dimensions["D"].width = 20
    summary.freeze_panes = "A3"

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    wb.save(OUTPUT_PATH)

    total_kg = sum(money(row.kg) for row in rows)
    total_net = sum(money(row.mal_bedeli) for row in rows)
    total_kdv = total_net * 0.01
    total_gross = total_net + total_kdv
    print(f"DOSYA: {OUTPUT_PATH}")
    print(f"FATURA: {len(rows)}")
    print(f"KG: {total_kg:.2f}")
    print(f"MAL_BEDELI: {total_net:.2f}")
    print(f"KDV: {total_kdv:.2f}")
    print(f"KDV_DAHIL: {total_gross:.2f}")
    return {"path": OUTPUT_PATH, "fatura": len(rows), "kg": total_kg, "mal_bedeli": total_net, "kdv": total_kdv, "kdv_dahil": total_gross}
