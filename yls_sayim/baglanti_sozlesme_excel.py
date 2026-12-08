import frappe
from collections import defaultdict
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


OUTPUT_PATH = "/home/frappe/frappe-bench/sites/furisan.local/private/files/baglanti_sozlesmeleri_fiyatli_2026.xlsx"


def set_widths(ws, widths):
    for column, width in widths.items():
        ws.column_dimensions[column].width = width


def style_header(row):
    fill = PatternFill("solid", fgColor="1F4E78")
    font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    for cell in row:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def format_table(ws, header_row, start_row, end_row, currency_cols=(), qty_cols=()):
    thin = Side(style="thin", color="D9E2F3")
    for row in ws.iter_rows(min_row=start_row, max_row=end_row):
        for cell in row:
            cell.font = Font(name="Arial", size=10)
            cell.border = Border(bottom=thin)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        for column in qty_cols:
            row[column - 1].number_format = '#,##0.00'
            row[column - 1].alignment = Alignment(horizontal="right", vertical="top")
        for column in currency_cols:
            row[column - 1].number_format = '#,##0.00'
            row[column - 1].alignment = Alignment(horizontal="right", vertical="top")
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(ws.max_column)}{end_row}"
    ws.freeze_panes = f"A{header_row + 1}"


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            so.name AS siparis_no,
            so.transaction_date AS tarih,
            COALESCE(NULLIF(so.customer_name, ''), so.customer) AS musteri,
            so.status AS durum,
            so.currency AS para_birimi,
            soi.idx AS satir_no,
            soi.item_code AS urun_kodu,
            soi.item_name AS urun_adi,
            soi.qty AS miktar,
            soi.uom AS birim,
            soi.rate AS birim_fiyat,
            soi.amount AS satir_tutari,
            COALESCE(soi.delivery_date, so.delivery_date) AS teslim_tarihi
        FROM `tabSales Order` so
        INNER JOIN `tabSales Order Item` soi ON soi.parent = so.name
        WHERE so.docstatus = 1
          AND COALESCE(soi.rate, 0) <> 0
        ORDER BY so.transaction_date ASC, so.name ASC, soi.idx ASC
        """,
        as_dict=True,
    )

    order_summary = {}
    product_summary = defaultdict(lambda: {"satir": 0, "miktar": 0.0, "tutar": 0.0})
    for row in rows:
        order = order_summary.setdefault(
            row.siparis_no,
            {
                "tarih": row.tarih,
                "musteri": row.musteri,
                "durum": row.durum,
                "para_birimi": row.para_birimi,
                "satir": 0,
                "miktar": 0.0,
                "tutar": 0.0,
            },
        )
        order["satir"] += 1
        order["miktar"] += float(row.miktar or 0)
        order["tutar"] += float(row.satir_tutari or 0)
        key = (row.urun_kodu, row.urun_adi, row.birim)
        product_summary[key]["satir"] += 1
        product_summary[key]["miktar"] += float(row.miktar or 0)
        product_summary[key]["tutar"] += float(row.satir_tutari or 0)

    wb = Workbook()
    ws = wb.active
    ws.title = "Fiyatlı Bağlantılar"
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:J1")
    ws["A1"] = "FİYATLI BAĞLANTI SÖZLEŞMELERİ / SATIŞ SİPARİŞLERİ"
    ws["A1"].font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor="17365D")
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.merge_cells("A2:J2")
    ws["A2"] = "Kaynak: ERPNext Sales Order | Kapsam: Onaylı ve birim fiyatı 0 TL olmayan ürün satırları"
    ws["A2"].font = Font(name="Arial", size=10, italic=True)
    ws["A2"].alignment = Alignment(horizontal="left")

    headers = ["Tarih", "Sipariş No", "Müşteri", "Ürün Kodu", "Ürün Adı", "Miktar", "Birim", "Birim Fiyat", "Satır Tutarı", "Teslim Tarihi / Durum"]
    ws.append([])
    ws.append(headers)
    style_header(ws[4])
    for row in rows:
        ws.append([
            row.tarih,
            row.siparis_no,
            row.musteri,
            row.urun_kodu,
            row.urun_adi,
            float(row.miktar or 0),
            row.birim,
            float(row.birim_fiyat or 0),
            float(row.satir_tutari or 0),
            f"{row.teslim_tarihi or ''} / {row.durum or ''}",
        ])
    total_row = ws.max_row + 1
    ws.cell(total_row, 1, "TOPLAM")
    ws.cell(total_row, 6, f"=SUM(F5:F{total_row - 1})")
    ws.cell(total_row, 9, f"=SUM(I5:I{total_row - 1})")
    for cell in ws[total_row]:
        cell.font = Font(name="Arial", size=10, bold=True)
        cell.fill = PatternFill("solid", fgColor="D9EAD3")
    format_table(ws, 4, 5, total_row - 1, currency_cols=(8, 9), qty_cols=(6,))
    set_widths(ws, {"A": 13, "B": 23, "C": 43, "D": 16, "E": 48, "F": 14, "G": 10, "H": 16, "I": 17, "J": 24})

    ws2 = wb.create_sheet("Sipariş Özeti")
    ws2.sheet_view.showGridLines = False
    ws2.merge_cells("A1:H1")
    ws2["A1"] = "FİYATLI BAĞLANTI / SİPARİŞ ÖZETİ"
    ws2["A1"].font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    ws2["A1"].fill = PatternFill("solid", fgColor="17365D")
    ws2["A1"].alignment = Alignment(horizontal="center")
    ws2.append([])
    ws2.append(["Tarih", "Sipariş No", "Müşteri", "Fiyatlı Satır", "Toplam Miktar", "Para Birimi", "Fiyatlı Satır Toplamı", "Durum"])
    style_header(ws2[3])
    for number, data in order_summary.items():
        ws2.append([data["tarih"], number, data["musteri"], data["satir"], data["miktar"], data["para_birimi"], data["tutar"], data["durum"]])
    summary_total_row = ws2.max_row + 1
    ws2.cell(summary_total_row, 1, "TOPLAM")
    ws2.cell(summary_total_row, 7, f"=SUM(G4:G{summary_total_row - 1})")
    for cell in ws2[summary_total_row]:
        cell.font = Font(name="Arial", size=10, bold=True)
        cell.fill = PatternFill("solid", fgColor="D9EAD3")
    format_table(ws2, 3, 4, summary_total_row - 1, currency_cols=(7,), qty_cols=(5,))
    set_widths(ws2, {"A": 13, "B": 23, "C": 45, "D": 14, "E": 16, "F": 12, "G": 22, "H": 22})

    ws3 = wb.create_sheet("Ürün Özeti")
    ws3.sheet_view.showGridLines = False
    ws3.merge_cells("A1:G1")
    ws3["A1"] = "ÜRÜN BAZLI FİYATLI BAĞLANTI ÖZETİ"
    ws3["A1"].font = Font(name="Arial", size=14, bold=True, color="FFFFFF")
    ws3["A1"].fill = PatternFill("solid", fgColor="17365D")
    ws3["A1"].alignment = Alignment(horizontal="center")
    ws3.append([])
    ws3.append(["Ürün Kodu", "Ürün Adı", "Birim", "Satır", "Toplam Miktar", "Toplam Tutar", "Ağırlıklı Ortalama Fiyat"])
    style_header(ws3[3])
    for (code, name, uom), data in sorted(product_summary.items(), key=lambda pair: (-pair[1]["tutar"], pair[0][0])):
        average = data["tutar"] / data["miktar"] if data["miktar"] else 0
        ws3.append([code, name, uom, data["satir"], data["miktar"], data["tutar"], average])
    product_total_row = ws3.max_row + 1
    ws3.cell(product_total_row, 1, "TOPLAM")
    ws3.cell(product_total_row, 5, f"=SUM(E4:E{product_total_row - 1})")
    ws3.cell(product_total_row, 6, f"=SUM(F4:F{product_total_row - 1})")
    for cell in ws3[product_total_row]:
        cell.font = Font(name="Arial", size=10, bold=True)
        cell.fill = PatternFill("solid", fgColor="D9EAD3")
    format_table(ws3, 3, 4, product_total_row - 1, currency_cols=(6, 7), qty_cols=(5,))
    set_widths(ws3, {"A": 18, "B": 55, "C": 12, "D": 10, "E": 16, "F": 18, "G": 24})

    wb.save(OUTPUT_PATH)
    print(f"Excel oluşturuldu: {OUTPUT_PATH}")
    print(f"Fiyatlı sipariş: {len(order_summary)} | Fiyatlı ürün satırı: {len(rows)}")
    return OUTPUT_PATH
