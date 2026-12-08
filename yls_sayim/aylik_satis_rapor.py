# -*- coding: utf-8 -*-
"""Temmuz, Ağustos, Eylül 2026 satış raporu → müşteri bazlı liste + Excel."""
import frappe
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

AYLAR = {"2026-07": "Temmuz", "2026-08": "Ağustos", "2026-09": "Eylül"}
RAPOR_TARIHI = "06.10.2026"


def execute():
    # ---------- 1) FETCH ----------
    inv = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer, si.customer_name,
               si.net_total, si.total_taxes_and_charges, si.grand_total, si.is_return
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1
          AND si.posting_date >= '2026-07-01' AND si.posting_date <= '2026-09-30'
        ORDER BY si.posting_date, si.name
        """, as_dict=True)
    print(f"## FATURA: {len(inv)} (iade: {sum(1 for x in inv if x['is_return'])})")

    inv_names = tuple(x["name"] for x in inv)
    lines = frappe.db.sql(
        """
        SELECT sii.parent AS fatura, sii.item_code, sii.item_name, sii.qty, sii.uom,
               sii.net_rate, sii.net_amount
        FROM `tabSales Invoice Item` sii
        WHERE sii.parent IN %(n)s
        ORDER BY sii.parent, sii.idx
        """, {"n": inv_names}, as_dict=True)
    print(f"## SATIR: {len(lines)}")

    # ---------- 2) DOĞRULAMA ----------
    t_inv_net = sum(float(x["net_total"] or 0) for x in inv)
    t_lin_net = sum(float(x["net_amount"] or 0) for x in lines)
    t_kdv = sum(float(x["total_taxes_and_charges"] or 0) for x in inv)
    t_brut = sum(float(x["grand_total"] or 0) for x in inv)
    print(f"## DOĞRULAMA: fatura net {t_inv_net:,.2f} | satır net {t_lin_net:,.2f} | fark {t_inv_net - t_lin_net:,.2f}")
    print(f"## KDV: {t_kdv:,.2f} | GENEL TOPLAM (KDV dahil): {t_brut:,.2f}")

    # ---------- 3) AY ÖZETİ ----------
    per_ay = {a: {"fatura": 0, "adet": 0.0, "kg": 0.0, "net": 0.0, "kdv": 0.0, "brut": 0.0} for a in AYLAR}
    inv_by_name = {x["name"]: x for x in inv}
    for x in inv:
        a = str(x["posting_date"])[:7]
        if a in per_ay:
            per_ay[a]["fatura"] += 1
            per_ay[a]["net"] += float(x["net_total"] or 0)
            per_ay[a]["kdv"] += float(x["total_taxes_and_charges"] or 0)
            per_ay[a]["brut"] += float(x["grand_total"] or 0)
    for l in lines:
        a = str(inv_by_name[l["fatura"]]["posting_date"])[:7]
        q = float(l["qty"] or 0)
        if a in per_ay:
            if l["uom"] == "ADET":
                per_ay[a]["adet"] += q
            elif l["uom"] == "Kg":
                per_ay[a]["kg"] += q

    # ---------- 4) MÜŞTERİ ÖZETİ ----------
    musteri = {}
    for x in inv:
        k = x["customer"]
        m = musteri.setdefault(k, {"ad": x["customer_name"] or k, "fatura": 0, "adet": 0.0, "kg": 0.0,
                                   "net": 0.0, "kdv": 0.0, "brut": 0.0, "iade": 0})
        m["fatura"] += 1
        m["net"] += float(x["net_total"] or 0)
        m["kdv"] += float(x["total_taxes_and_charges"] or 0)
        m["brut"] += float(x["grand_total"] or 0)
        if x["is_return"]:
            m["iade"] += 1
    for l in lines:
        k = inv_by_name[l["fatura"]]["customer"]
        q = float(l["qty"] or 0)
        if l["uom"] == "ADET":
            musteri[k]["adet"] += q
        elif l["uom"] == "Kg":
            musteri[k]["kg"] += q

    # ---------- 5) EXCEL ----------
    wb = Workbook()
    hdr_font = Font(bold=True, color="FFFFFF")
    hdr_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)

    def yaz_baslik(ws, basliklar):
        ws.append(basliklar)
        for c in ws[1]:
            c.font = hdr_font
            c.fill = hdr_fill
            c.alignment = Alignment(horizontal="center")

    # — Sayfa 1: Ay Özeti
    ws = wb.active
    ws.title = "Ay Özeti"
    yaz_baslik(ws, ["Ay", "Fatura", "İade", "Toplam ADET", "Toplam Kg", "Net (KDV hariç)", "KDV", "Genel Toplam (KDV dahil)"])
    for a, ad in AYLAR.items():
        d = per_ay[a]
        iade_n = sum(1 for x in inv if str(x["posting_date"])[:7] == a and x["is_return"])
        ws.append([ad, d["fatura"], iade_n, d["adet"], d["kg"], d["net"], d["kdv"], d["brut"]])
    ws.append(["TOPLAM", len(inv), sum(1 for x in inv if x["is_return"]),
               sum(d["adet"] for d in per_ay.values()), sum(d["kg"] for d in per_ay.values()),
               t_inv_net, t_kdv, t_brut])
    for c in ws[ws.max_row]:
        c.font = bold
    ws.append([])
    ws.append([f"Rapor tarihi: {RAPOR_TARIHI} — Yalnızca onaylı (docstatus=1) satış faturaları; iadeler negatif satır olarak dahildir."])
    ws.append(["Not: 1 kg = 1 kg; ADET ve Kg toplamları ayrı sütunlarda, birim karıştırılmamıştır."])
    for col, w in zip("ABCDEFGH", [12, 9, 8, 14, 12, 20, 14, 24]):
        ws.column_dimensions[col].width = w
    for r in range(2, ws.max_row + 1):
        for c in range(6, 9):
            ws.cell(row=r, column=c).number_format = "#,##0.00"
        ws.cell(row=r, column=4).number_format = "#,##0"
        ws.cell(row=r, column=5).number_format = "#,##0"

    # — Sayfa 2: Müşteri Özeti
    ws2 = wb.create_sheet("Müşteri Özeti")
    yaz_baslik(ws2, ["Müşteri Kodu", "Müşteri", "Fatura", "İade", "Toplam ADET", "Toplam Kg",
                     "Net (KDV hariç)", "KDV", "Genel Toplam (KDV dahil)"])
    sirali = sorted(musteri.items(), key=lambda kv: -kv[1]["brut"])
    for k, m in sirali:
        ws2.append([k, m["ad"], m["fatura"], m["iade"] or "", m["adet"] or "", m["kg"] or "",
                    m["net"], m["kdv"], m["brut"]])
    ws2.append(["", "TOPLAM", len(inv), sum(1 for x in inv if x["is_return"]),
                sum(m["adet"] for m in musteri.values()), sum(m["kg"] for m in musteri.values()),
                t_inv_net, t_kdv, t_brut])
    for c in ws2[ws2.max_row]:
        c.font = bold
    for col, w in zip("ABCDEFGHI", [14, 42, 8, 8, 13, 11, 18, 13, 22]):
        ws2.column_dimensions[col].width = w
    for r in range(2, ws2.max_row + 1):
        for c in (7, 8, 9):
            ws2.cell(row=r, column=c).number_format = "#,##0.00"
        for c in (5, 6):
            ws2.cell(row=r, column=c).number_format = "#,##0"

    # — Sayfa 3: Fatura Listesi (müşteri bazında)
    ws3 = wb.create_sheet("Fatura Listesi")
    yaz_baslik(ws3, ["Tarih", "Ay", "Fatura No", "Müşteri Kodu", "Müşteri",
                     "Net (KDV hariç)", "KDV", "Genel Toplam (KDV dahil)", "İade"])
    inv_sirali = sorted(inv, key=lambda x: (x["customer_name"] or "", str(x["posting_date"]), x["name"]))
    for x in inv_sirali:
        a = str(x["posting_date"])[:7]
        ws3.append([str(x["posting_date"]), AYLAR.get(a, a), x["name"], x["customer"], x["customer_name"],
                    float(x["net_total"] or 0), float(x["total_taxes_and_charges"] or 0),
                    float(x["grand_total"] or 0), "İADE" if x["is_return"] else ""])
    ws3.append(["", "", "TOPLAM", f"{len(inv)} fatura", "", t_inv_net, t_kdv, t_brut, ""])
    for c in ws3[ws3.max_row]:
        c.font = bold
    for col, w in zip("ABCDEFGHI", [11, 10, 22, 13, 38, 17, 13, 22, 7]):
        ws3.column_dimensions[col].width = w
    for r in range(2, ws3.max_row + 1):
        for c in (6, 7, 8):
            ws3.cell(row=r, column=c).number_format = "#,##0.00"

    # — Sayfa 4: Satır Detayı
    ws4 = wb.create_sheet("Satır Detayı")
    yaz_baslik(ws4, ["Tarih", "Ay", "Fatura No", "Müşteri Kodu", "Müşteri", "Ürün Kodu", "Ürün Adı",
                     "Miktar", "Birim", "Birim Fiyat (KDV hariç)", "Net Tutar", "İade"])
    lin_sirali = sorted(lines, key=lambda l: (inv_by_name[l["fatura"]]["customer_name"] or "",
                                              str(inv_by_name[l["fatura"]]["posting_date"]),
                                              l["fatura"], l["item_name"] or ""))
    for l in lin_sirali:
        x = inv_by_name[l["fatura"]]
        a = str(x["posting_date"])[:7]
        ws4.append([str(x["posting_date"]), AYLAR.get(a, a), l["fatura"], x["customer"], x["customer_name"],
                    l["item_code"], l["item_name"], float(l["qty"] or 0), l["uom"],
                    float(l["net_rate"] or 0), float(l["net_amount"] or 0),
                    "İADE" if x["is_return"] else ""])
    ws4.append(["", "", "TOPLAM", f"{len(lines)} satır", "", "", "",
                sum(d["adet"] for d in per_ay.values()), "ADET (ayrıca "
                + f"{sum(d['kg'] for d in per_ay.values()):,.0f} Kg)", "", t_lin_net, ""])
    for c in ws4[ws4.max_row]:
        c.font = bold
    for col, w in zip("ABCDEFGHIJKL", [11, 10, 22, 13, 34, 12, 44, 11, 8, 20, 16, 7]):
        ws4.column_dimensions[col].width = w
    for r in range(2, ws4.max_row + 1):
        ws4.cell(row=r, column=8).number_format = "#,##0"
        for c in (10, 11):
            ws4.cell(row=r, column=c).number_format = "#,##0.00"

    yol = "/home/frappe/furisan_2026_temmuz_agustos_eylul_satis_raporu.xlsx"
    wb.save(yol)
    print(f"\n## EXCEL: {yol}")

    # ---------- 6) DÖNÜŞ ----------
    for a, ad in AYLAR.items():
        d = per_ay[a]
        print(f"| {ad} | {d['fatura']} fatura | ADET {d['adet']:,.0f} | Net {d['net']:,.2f} | Toplam {d['brut']:,.2f} |")
    print(f"| TOPLAM | {len(inv)} fatura | {len(lines)} satır | {len(musteri)} müşteri |")
    return {}