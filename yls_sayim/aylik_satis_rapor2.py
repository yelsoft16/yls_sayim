# -*- coding: utf-8 -*-
"""Temmuz-Ağustos-Eylül 2026 satış raporu v2 — müşteri ADI bazında birleştirilmiş."""
import frappe
import re
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

AYLAR = {"2026-07": "Temmuz", "2026-08": "Ağustos", "2026-09": "Eylül"}
RAPOR_TARIHI = "06.10.2026"


def norm(ad):
    return re.sub(r"\s+", " ", (ad or "").upper().strip())


def execute():
    inv = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer, si.customer_name,
               si.net_total, si.total_taxes_and_charges, si.grand_total, si.is_return
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1
          AND si.posting_date >= '2026-07-01' AND si.posting_date <= '2026-09-30'
        ORDER BY si.posting_date, si.name
        """, as_dict=True)
    inv_names = tuple(x["name"] for x in inv)
    lines = frappe.db.sql(
        """
        SELECT sii.parent AS fatura, sii.item_code, sii.item_name, sii.qty, sii.uom,
               sii.net_rate, sii.net_amount
        FROM `tabSales Invoice Item` sii
        WHERE sii.parent IN %(n)s
        ORDER BY sii.parent, sii.idx
        """, {"n": inv_names}, as_dict=True)

    inv_by = {x["name"]: x for x in inv}
    t_inv_net = sum(float(x["net_total"] or 0) for x in inv)
    t_lin_net = sum(float(l["net_amount"] or 0) for l in lines)
    t_kdv = sum(float(x["total_taxes_and_charges"] or 0) for x in inv)
    t_brut = sum(float(x["grand_total"] or 0) for x in inv)
    print(f"## FATURA {len(inv)} | SATIR {len(lines)} | net {t_inv_net:,.2f} = satır {t_lin_net:,.2f} | fark {t_inv_net-t_lin_net:,.2f}")

    # Ay özeti
    per_ay = {a: {"fatura": 0, "adet": 0.0, "kg": 0.0, "net": 0.0, "kdv": 0.0, "brut": 0.0, "iade": 0} for a in AYLAR}
    for x in inv:
        a = str(x["posting_date"])[:7]
        if a in per_ay:
            per_ay[a]["fatura"] += 1
            per_ay[a]["net"] += float(x["net_total"] or 0)
            per_ay[a]["kdv"] += float(x["total_taxes_and_charges"] or 0)
            per_ay[a]["brut"] += float(x["grand_total"] or 0)
            if x["is_return"]:
                per_ay[a]["iade"] += 1
    for l in lines:
        a = str(inv_by[l["fatura"]]["posting_date"])[:7]
        if a in per_ay:
            if l["uom"] == "ADET":
                per_ay[a]["adet"] += float(l["qty"] or 0)
            elif l["uom"] == "Kg":
                per_ay[a]["kg"] += float(l["qty"] or 0)

    # Müşteri ADI bazında birleştirme (mükerrer kartlar tek satır)
    mgrup = defaultdict(lambda: {"kodlar": [], "ad": "", "fatura": 0, "adet": 0.0, "kg": 0.0,
                                 "net": 0.0, "kdv": 0.0, "brut": 0.0, "iade": 0})
    for x in inv:
        k = norm(x["customer_name"])
        g = mgrup[k]
        if not g["ad"]:
            g["ad"] = x["customer_name"]
        if x["customer"] not in g["kodlar"]:
            g["kodlar"].append(x["customer"])
        g["fatura"] += 1
        g["net"] += float(x["net_total"] or 0)
        g["kdv"] += float(x["total_taxes_and_charges"] or 0)
        g["brut"] += float(x["grand_total"] or 0)
        if x["is_return"]:
            g["iade"] += 1
    for l in lines:
        k = norm(inv_by[l["fatura"]]["customer_name"])
        if l["uom"] == "ADET":
            mgrup[k]["adet"] += float(l["qty"] or 0)
        elif l["uom"] == "Kg":
            mgrup[k]["kg"] += float(l["qty"] or 0)

    # ---- EXCEL ----
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)

    def bas(ws, bl):
        ws.append(bl)
        for c in ws[1]:
            c.font = hf
            c.fill = hfill
            c.alignment = Alignment(horizontal="center")

    ws = wb.active
    ws.title = "Ay Özeti"
    bas(ws, ["Ay", "Fatura", "İade", "Toplam ADET", "Toplam Kg", "Net (KDV hariç)", "KDV", "Genel Toplam (KDV dahil)"])
    for a, ad in AYLAR.items():
        d = per_ay[a]
        ws.append([ad, d["fatura"], d["iade"], d["adet"] or "", d["kg"] or "", d["net"], d["kdv"], d["brut"]])
    ws.append(["TOPLAM", len(inv), sum(d["iade"] for d in per_ay.values()),
               sum(d["adet"] for d in per_ay.values()), sum(d["kg"] for d in per_ay.values()),
               t_inv_net, t_kdv, t_brut])
    for c in ws[ws.max_row]:
        c.font = bold
    ws.append([])
    ws.append([f"Rapor tarihi: {RAPOR_TARIHI} — Kaynak: yalnızca onaylı (docstatus=1) Sales Invoice; iadeler negatif olarak dahildir."])
    ws.append(["ADET ve Kg ayrı sütunlarda tutulur; birimler karıştırılmaz. Müşteri özeti, mükerrer cari kartları ad bazında birleştirir."])
    for col, w in zip("ABCDEFGH", [12, 9, 8, 13, 12, 19, 13, 23]):
        ws.column_dimensions[col].width = w
    for r in range(2, ws.max_row + 1):
        for c in (6, 7, 8):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    ws2 = wb.create_sheet("Müşteri Özeti")
    bas(ws2, ["Müşteri", "Cari Kodlar", "Fatura", "İade", "Toplam ADET", "Toplam Kg",
              "Net (KDV hariç)", "KDV", "Genel Toplam (KDV dahil)"])
    for k, g in sorted(mgrup.items(), key=lambda kv: -kv[1]["brut"]):
        ws2.append([g["ad"], ", ".join(g["kodlar"]), g["fatura"], g["iade"] or "",
                    g["adet"] or "", g["kg"] or "", g["net"], g["kdv"], g["brut"]])
    ws2.append(["TOPLAM", f"{len(mgrup)} müşteri", len(inv), sum(d["iade"] for d in per_ay.values()),
                sum(g["adet"] for g in mgrup.values()), sum(g["kg"] for g in mgrup.values()),
                t_inv_net, t_kdv, t_brut])
    for c in ws2[ws2.max_row]:
        c.font = bold
    for col, w in zip("ABCDEFGHI", [44, 22, 8, 8, 12, 10, 18, 13, 22]):
        ws2.column_dimensions[col].width = w
    for r in range(2, ws2.max_row + 1):
        for c in (7, 8, 9):
            ws2.cell(row=r, column=c).number_format = "#,##0.00"
        for c in (5, 6):
            ws2.cell(row=r, column=c).number_format = "#,##0"

    ws3 = wb.create_sheet("Fatura Listesi")
    bas(ws3, ["Tarih", "Ay", "Fatura No", "Müşteri Kodu", "Müşteri",
              "Net (KDV hariç)", "KDV", "Genel Toplam (KDV dahil)", "İade"])
    for x in sorted(inv, key=lambda x: (norm(x["customer_name"]), str(x["posting_date"]), x["name"])):
        a = str(x["posting_date"])[:7]
        ws3.append([str(x["posting_date"]), AYLAR.get(a, a), x["name"], x["customer"], x["customer_name"],
                    float(x["net_total"] or 0), float(x["total_taxes_and_charges"] or 0),
                    float(x["grand_total"] or 0), "İADE" if x["is_return"] else ""])
    ws3.append(["", "", "TOPLAM", f"{len(inv)} fatura", "", t_inv_net, t_kdv, t_brut, ""])
    for c in ws3[ws3.max_row]:
        c.font = bold
    for col, w in zip("ABCDEFGHI", [11, 10, 22, 13, 40, 17, 13, 22, 7]):
        ws3.column_dimensions[col].width = w
    for r in range(2, ws3.max_row + 1):
        for c in (6, 7, 8):
            ws3.cell(row=r, column=c).number_format = "#,##0.00"

    ws4 = wb.create_sheet("Satır Detayı")
    bas(ws4, ["Tarih", "Ay", "Fatura No", "Müşteri Kodu", "Müşteri", "Ürün Kodu", "Ürün Adı",
              "Miktar", "Birim", "Birim Fiyat (KDV hariç)", "Net Tutar", "İade"])
    for l in sorted(lines, key=lambda l: (norm(inv_by[l["fatura"]]["customer_name"]),
                                          str(inv_by[l["fatura"]]["posting_date"]), l["fatura"], l["item_name"] or "")):
        x = inv_by[l["fatura"]]
        a = str(x["posting_date"])[:7]
        ws4.append([str(x["posting_date"]), AYLAR.get(a, a), l["fatura"], x["customer"], x["customer_name"],
                    l["item_code"], l["item_name"], float(l["qty"] or 0), l["uom"],
                    float(l["net_rate"] or 0), float(l["net_amount"] or 0),
                    "İADE" if x["is_return"] else ""])
    ws4.append(["", "", "TOPLAM", f"{len(lines)} satır", "", "", "",
                sum(g["adet"] for g in mgrup.values()), f"ADET | {sum(g['kg'] for g in mgrup.values()):,.0f} Kg",
                "", t_lin_net, ""])
    for c in ws4[ws4.max_row]:
        c.font = bold
    for col, w in zip("ABCDEFGHIJKL", [11, 10, 22, 13, 36, 12, 46, 11, 8, 20, 16, 7]):
        ws4.column_dimensions[col].width = w
    for r in range(2, ws4.max_row + 1):
        ws4.cell(row=r, column=8).number_format = "#,##0"
        for c in (10, 11):
            ws4.cell(row=r, column=c).number_format = "#,##0.00"

    yol = "/home/frappe/furisan_2026_temmuz_agustos_eylul_satis_raporu.xlsx"
    wb.save(yol)
    print(f"## EXCEL: {yol}")
    print(f"## Birleşik müşteri: {len(mgrup)} | ham kart: {len(set(x['customer'] for x in inv))}")
    for a, ad in AYLAR.items():
        d = per_ay[a]
        print(f"| {ad} | {d['fatura']} fatura | ADET {d['adet']:,.0f} | Kg {d['kg']:,.0f} | Net {d['net']:,.2f} | Toplam {d['brut']:,.2f} |")
    return {}