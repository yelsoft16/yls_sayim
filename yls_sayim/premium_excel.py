# -*- coding: utf-8 -*-
"""MME 0013 Premium Elma 6/1 üretim listesi → Excel."""
import frappe
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


def execute():
    rows = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, sed.qty, sed.uom, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
          AND sed.item_code = 'MME 0013'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date, se.posting_time, se.name
        """, as_dict=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "MME 0013 Üretim"

    baslik = Font(bold=True, color="FFFFFF")
    dolgu = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")

    ws.append(["Sıra", "Tarih", "Saat", "Stok Fişi", "İş Emri (WO)", "Miktar (Adet)", "Birim", "Hedef Depo"])
    for c in ws[1]:
        c.font = baslik
        c.fill = dolgu
        c.alignment = Alignment(horizontal="center")

    toplam = 0.0
    for i, r in enumerate(rows, 1):
        saat = str(r["posting_time"])[:8]
        q = float(r["qty"] or 0)
        toplam += q
        ws.append([i, str(r["posting_date"]), saat, r["name"], r["work_order"] or "", q, r["uom"], r["t_warehouse"]])

    ws.append([])
    ws.append(["", "TOPLAM", "", f"{len(rows)} fiş", "", toplam, "ADET", ""])
    son = ws.max_row
    for c in ws[son]:
        c.font = Font(bold=True)
    ws[son][5].number_format = "#,##0"

    for col, w in zip("ABCDEFGH", [6, 12, 10, 22, 20, 14, 8, 22]):
        ws.column_dimensions[col].width = w

    y = "/home/frappe/MME_0013_Premium_Elma_6-1_Uretim.xlsx"
    wb.save(y)
    print(f"## EXCEL: {y}")
    print(f"## {len(rows)} fiş | {toplam:,.0f} adet")
    return {}