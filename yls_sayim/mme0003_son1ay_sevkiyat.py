import frappe
from collections import defaultdict
from datetime import date, timedelta

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter


def execute():
    ITEM = "MME 0003"
    bugun = date.today()
    baslangic = bugun - timedelta(days=30)

    it = frappe.db.sql(
        "SELECT name, item_name, item_group, has_batch_no FROM `tabItem` WHERE name=%s",
        ITEM,
        as_dict=True,
    )
    print("ITEM|", it)

    rows = frappe.db.sql(
        """
        SELECT dni.parent dn, dni.qty, dni.uom, dni.item_code,
               dn.customer, dn.customer_name, dn.posting_date, dn.posting_time,
               dn.docstatus, dn.is_return, dn.name dn_name
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name = dni.parent
        WHERE dni.item_code = %s
          AND dn.docstatus = 1
          AND dn.posting_date >= %s
          AND dn.posting_date <= %s
        ORDER BY dn.posting_date, dn.posting_time, dn.name
        """,
        (ITEM, baslangic, bugun),
        as_dict=True,
    )
    print("DN_SATIR|", len(rows))
    toplam = 0.0
    # her evrak için tek satır varsa qty direk; çok satır olabilir mi? item bazlı filtrede aynı DN'de aynı item tek satır olur
    per_dn = defaultdict(float)
    per_cust = defaultdict(float)
    detay = []
    for r in rows:
        per_dn[r.dn] += r.qty
        per_cust[r.customer_name] += r.qty
        toplam += r.qty
        detay.append(r)

    # müşteri kodu da göster
    cust_map = {}
    for r in rows:
        cust_map[r.customer_name] = r.customer

    print("TOPLAM|", toplam)
    print("TARİH_ARALIK|", baslangic, "->", bugun)
    for dn, q in sorted(per_dn.items()):
        print("DN|", dn, "|q=", q)
    print("---MÜŞTERİ---")
    for c, q in sorted(per_cust.items(), key=lambda x: -x[1]):
        print("CUST|", c, "|", cust_map.get(c, "?"), "|q=", q)

    # ---- EXCEL ----
    wb = Workbook()
    ws = wb.active
    ws.title = "Evrak Detay"
    baslik_font = Font(bold=True, color="FFFFFF")
    baslik_fill = PatternFill("solid", fgColor="4472C4")
    hdr = ["Evrak No", "Tarih", "Saat", "Müşteri Kodu", "Müşteri", "Miktar", "Birim"]
    ws.append(hdr)
    for c in range(1, len(hdr) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = baslik_font
        cell.fill = baslik_fill
        cell.alignment = Alignment(horizontal="center")
    for r in detay:
        ws.append([r.dn, str(r.posting_date), str(r.posting_time)[:8], r.customer, r.customer_name, float(r.qty), r.uom])
    # toplam satırı
    ws.append([])
    ws.append(["TOPLAM", "", "", "", "", float(toplam), ""])
    ws.cell(row=ws.max_row, column=6).font = Font(bold=True)

    ws2 = wb.create_sheet("Müşteri Özeti")
    ws2.append(["Müşteri Kodu", "Müşteri", "Toplam Miktar"])
    for c in range(1, 4):
        cell = ws2.cell(row=1, column=c)
        cell.font = baslik_font
        cell.fill = baslik_fill
        cell.alignment = Alignment(horizontal="center")
    for c, q in sorted(per_cust.items(), key=lambda x: -x[1]):
        ws2.append([cust_map.get(c, "?"), c, float(q)])
    ws2.append([])
    ws2.append(["", "TOPLAM", float(toplam)])
    ws2.cell(row=ws2.max_row, column=3).font = Font(bold=True)

    for w, col in [(24, 1), (12, 2), (10, 3), (40, 4), (12, 5)]:
        ws.column_dimensions[get_column_letter(w)].width = col
    for w, col in [(14, 1), (40, 2), (14, 3)]:
        ws2.column_dimensions[get_column_letter(w)].width = col

    out = "/home/frappe/MME_0003_Son1Ay_Sevkiyat.xlsx"
    wb.save(out)
    print("EXCEL|", out)