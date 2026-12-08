# -*- coding: utf-8 -*-
"""MME 0013 üretimlerinde elma hammaddesi tüketimi → Excel."""
import frappe
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment


def execute():
    rows = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time,
          (SELECT COALESCE(SUM(sed2.qty),0) FROM `tabStock Entry Detail` sed2
           WHERE sed2.parent=se.name AND sed2.item_code='HME 0003') AS elma,
          (SELECT COALESCE(SUM(sed3.qty),0) FROM `tabStock Entry Detail` sed3
           WHERE sed3.parent=se.name AND sed3.item_code='MME 0013') AS kova,
          (SELECT COALESCE(SUM(sed4.qty),0) FROM `tabStock Entry Detail` sed4
           WHERE sed4.parent=se.name AND sed4.item_code='YMM 0007') AS kabuk
        FROM `tabStock Entry` se
        WHERE se.docstatus=1 AND se.purpose='Manufacture'
          AND se.name IN ('MAT-STE-2026-00048','MAT-STE-2026-00049','MAT-STE-2026-00050','MAT-STE-2026-00051',
                          'MAT-STE-2026-00057','MAT-STE-2026-00060','MAT-STE-2026-00074',
                          'MAT-STE-2026-00685','MAT-STE-2026-00686','MAT-STE-2026-00687','MAT-STE-2026-00690',
                          'MAT-STE-2026-00704','MAT-STE-2026-00711')
        ORDER BY se.posting_date, se.posting_time
        """, as_dict=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Elma Tüketimi"

    baslik = Font(bold=True, color="FFFFFF")
    dolgu = PatternFill(start_color="375623", end_color="375623", fill_type="solid")

    ws.append(["Sıra", "Tarih", "Stok Fişi", "ELMA GRANNY (kg)", "Kova Çıktısı (adet)", "kg Elma / Kova", "Kabuk Püre Yan Ürün (bidon)"])
    for c in ws[1]:
        c.font = baslik
        c.fill = dolgu
        c.alignment = Alignment(horizontal="center")

    t_elma = t_kova = t_kabuk = 0.0
    for i, r in enumerate(rows, 1):
        e = float(r["elma"] or 0)
        k = float(r["kova"] or 0)
        kb = float(r["kabuk"] or 0)
        t_elma += e
        t_kova += k
        t_kabuk += kb
        oran = (e / k) if k else 0
        ws.append([i, str(r["posting_date"]), r["name"], e, int(k), round(oran, 4), kb if kb else ""])

    ws.append([])
    ws.append(["", "TOPLAM", f"{len(rows)} fiş", t_elma, int(t_kova), round(t_elma / t_kova, 4), round(t_kabuk, 3)])
    son = ws.max_row
    for c in ws[son]:
        c.font = Font(bold=True)
    for col_idx in (4,):
        ws[son][col_idx - 1].number_format = "#,##0.00"

    for col, w in zip("ABCDEFG", [6, 12, 22, 18, 18, 14, 26]):
        ws.column_dimensions[col].width = w

    y = "/home/frappe/MME_0013_Elma_Hammadde_Tuketimi.xlsx"
    wb.save(y)
    print(f"## EXCEL: {y}")
    print(f"## ELMA TOPLAM: {t_elma:,.2f} kg | {int(t_kova)} kova | ort {t_elma/t_kova:.4f} kg/kova")
    return {}