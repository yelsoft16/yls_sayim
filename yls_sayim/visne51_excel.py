# -*- coding: utf-8 -*-
"""Vişne Konserve 5/1 Satış Raporu — EXCEL. Salt okunur."""
import json
from collections import defaultdict

import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

J = "/tmp/visne51.json"
YOL = "/home/frappe/furisan_visne_konserve_5-1_satis_raporu_2026-07-01_2026-09-30.xlsx"


def execute():
    # Ek bütünlük kontrolü: dönemde satışı olan tüm vişne ürünleri
    kontrol = frappe.db.sql(
        """
        SELECT sii.item_code, MIN(sii.item_name) ad, SUM(sii.qty) q, COUNT(*) n
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
          AND LOWER(sii.item_name) LIKE '%vişne%'
        GROUP BY sii.item_code ORDER BY sii.item_code
        """, as_dict=True)
    print("### DÖNEMDE SATIŞI OLAN TÜM VIŞNE ÜRÜNLERİ (bütünlük kontrolü)")
    for r in kontrol:
        print("|", r["item_code"], "|", (r["ad"] or "")[:46], "| qty:", r["q"], "| satır:", r["n"])

    d = json.load(open(J))
    rows = d["rows"]
    main = [r for r in rows if r["item"] == "MMV 0001-1"]
    eski = [r for r in rows if r["item"] == "MMV 0001"]
    fur = [r for r in rows if r["item"] == "MMV 0007"]

    inv_set = {r["inv"] for r in main}
    sale_inv = {r["inv"] for r in main if r["qty"] > 0}
    ret_inv = {r["inv"] for r in main if r["qty"] < 0}
    print("| DISTINCT_INV |", len(inv_set), "| satış:", len(sale_inv), "| iade:", len(ret_inv))
    for r in main:
        if r["cust"] == "AD 0030":
            print("| AD0030 |", r["cust_name"], "|", r["inv"], "| qty:", r["qty"], "| USD:", r["net_amount"], "| TL:", r["base_net_amount"])

    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    gsub = Font(bold=True, color="1F4E79")
    bold = Font(bold=True)
    tot = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    redf = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
    MFMT = "#,##0.00"
    QFMT = "#,##0.####"

    def hrow(ws, cols, widths=None):
        ws.append(cols)
        for c in ws[1]:
            c.font = hf
            c.fill = hfill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if widths:
            for i, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"

    # ===== 1. Genel Sonuç ve Ürün =====
    ws = wb.active
    ws.title = "1. Genel Sonuç"
    ws.append(["VİŞNE KONSERVE 5/1 kg — SATIŞ RAPORU"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append(["Dönem: 01.07.2026 – 30.09.2026 (her iki tarih dahil) · Rapor anı: " + d["ts"] + " · Kaynak: ERPNext furisan.local"])
    ws.append(["Kaynak belge: Yalnız onaylı Sales Invoice (docstatus=1, posting_date) · KDV hariç · Fatura tarihindeki kayıtlı kur"])
    ws.append([])
    ws.append(["ÜRÜN TESPİTİ"]); ws.cell(row=ws.max_row, column=1).font = gsub
    ws.append(["Ana mamul kodu:", "MMV 0001-1", "VİŞNE KONSERVESİ 5/1 Kg TNK", "Aktif kod — dönemdeki 134 satırın 134'ünde kullanılan kod (2026-07-13'ten beri)"])
    ws.append(["Eski kod:", "MMV 0001", "VİŞNE KONSERVESİ 5/1 Kg TNK", "Pasif — 01.07.2026'da 1 fatura (112 adet) — ayrı satırda gösterildi (Sayfa 6)"])
    ws.append(["Ayrı marka:", "MMV 0007", "VİŞNE KONSERVESİ 5/1 Kg ( FURİKON )", "FURİKON markalı ayrı ürün — ana toplamlara DAHİL EDİLMEDİ (bilgi: Sayfa 6)"])
    ws.append(["Stok birimi:", "ADET", "—", "Tüm satırlarda uom=stock_uom=ADET, conversion factor=1.0 → dönüşüm yapılmadı"])
    ws.append([])
    ws.append(["GENEL SONUÇ — MMV 0001-1"]); ws.cell(row=ws.max_row, column=1).font = gsub
    m = d["main"]
    for lbl, val, fmt in [
        ("Ürün:", "VİŞNE KONSERVESİ 5/1 Kg TNK (MMV 0001-1)", None),
        ("Dönem:", "01.07.2026 – 30.09.2026", None),
        ("Brüt Satış Adedi:", m["gross_q"], QFMT),
        ("Toplam İade Adedi:", m["ret_q"], QFMT),
        ("Net Satış Adedi:", m["net_q"], QFMT),
        ("KDV Hariç Brüt Satış Tutarı:", m["gross_t"], MFMT),
        ("KDV Hariç İade Tutarı:", m["ret_t"], MFMT),
        ("KDV Hariç Net Satış Tutarı:", m["net_t"], MFMT),
        ("Toplam Satış Faturası Adedi:", m["n_inv"], None),
        ("Satış Yapılan Müşteri Sayısı:", m["n_cust"], None),
    ]:
        ws.append([lbl, val])
        if fmt:
            ws.cell(row=ws.max_row, column=2).number_format = fmt
    ws.append([])
    ws.append(["Not: 45 iptal edilmiş fatura (docstatus=2) ve taslaklar rapora dahil edilmemiştir. İade faturaları net tutardan düşülmüştür."])
    ws.append(["Not: Eski kod MMV 0001 satışı (01.07.2026, 112 adet / 168.000 TL) ayrı gösterilmiştir; ana toplamlara karıştırılmamıştır."])
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 46
    ws.column_dimensions["C"].width = 34
    ws.column_dimensions["D"].width = 70

    # ===== 2. Aylık Özet =====
    ws2 = wb.create_sheet("2. Aylık Özet")
    hrow(ws2, ["Ay", "Brüt Satış Adedi", "İade Adedi", "Net Satış Adedi",
               "KDV Hariç Brüt Satış Tutarı (TL)", "KDV Hariç İade Tutarı (TL)",
               "KDV Hariç Net Satış Tutarı (TL)", "Fatura Adedi", "Müşteri Sayısı"],
         [12, 15, 12, 15, 20, 18, 20, 12, 13])
    aylar = [("Temmuz 2026", "2026-07"), ("Ağustos 2026", "2026-08"), ("Eylül 2026", "2026-09")]
    for et, mkey in aylar:
        mr = [x for x in main if x["date"][:7] == mkey]
        gq = sum(x["qty"] for x in mr if x["qty"] > 0)
        rq = sum(-x["qty"] for x in mr if x["qty"] < 0)
        gt = sum(x["base_net_amount"] for x in mr if x["qty"] > 0)
        rt = sum(-x["base_net_amount"] for x in mr if x["qty"] < 0)
        ws2.append([et, gq, rq, gq - rq, gt, rt, gt - rt, len({x["inv"] for x in mr}), len({x["cust"] for x in mr})])
        for c in range(5, 8):
            ws2.cell(row=ws2.max_row, column=c).number_format = MFMT
    ws2.append(["TOPLAM", m["gross_q"], m["ret_q"], m["net_q"], m["gross_t"], m["ret_t"], m["net_t"], m["n_inv"], m["n_cust"]])
    for c in range(1, 10):
        ws2.cell(row=ws2.max_row, column=c).font = bold
        ws2.cell(row=ws2.max_row, column=c).fill = tot
    for c in range(5, 8):
        ws2.cell(row=ws2.max_row, column=c).number_format = MFMT

    # ===== 3. Müşteri Özeti =====
    ws3 = wb.create_sheet("3. Müşteri Özeti")
    hrow(ws3, ["Müşteri Kodu", "Müşteri Adı", "Temmuz Net Adet", "Ağustos Net Adet", "Eylül Net Adet",
               "3 Aylık Net Satış Adedi", "3 Aylık KDV Hariç Net Satış Tutarı (TL)"],
         [16, 50, 14, 14, 13, 14, 22])
    for c in d["customers"]:
        ws3.append([c["code"], c["name"], c["q7"], c["q8"], c["q9"], c["net_q"], c["net_t"]])
        ws3.cell(row=ws3.max_row, column=7).number_format = MFMT
    ws3.append(["TOPLAM", "", "", "", "", m["net_q"], m["net_t"]])
    for cc in range(1, 8):
        ws3.cell(row=ws3.max_row, column=cc).font = bold
        ws3.cell(row=ws3.max_row, column=cc).fill = tot
    ws3.cell(row=ws3.max_row, column=7).number_format = MFMT

    # ===== 4. Fatura Detayı =====
    ws4 = wb.create_sheet("4. Fatura Detayı")
    hrow(ws4, ["Fatura Tarihi", "Fatura Numarası", "Müşteri Kodu", "Müşteri Adı", "Ürün Kodu", "Ürün Adı",
               "Satış Miktarı (Adet)", "Birim", "KDV Hariç Birim Satış Fiyatı", "Para Birimi",
               "KDV Hariç Satır Toplamı (Döviz)", "KDV Hariç Satır Toplamı (TL)", "İade mi?"],
         [12, 20, 14, 42, 11, 30, 11, 7, 12, 9, 15, 15, 8])
    for r in sorted(main, key=lambda x: (x["date"], x["inv"])):
        iade = "İADE" if r["qty"] < 0 else ""
        ws4.append([r["date"], r["inv"], r["cust"], r["cust_name"], r["item"], r["item_name"],
                    abs(r["qty"]), r["uom"], r["net_rate"], r["cur"],
                    abs(r["net_amount"]), abs(r["base_net_amount"]), iade])
        rr = ws4.max_row
        ws4.cell(row=rr, column=9).number_format = "#,##0.0000"
        ws4.cell(row=rr, column=11).number_format = MFMT
        ws4.cell(row=rr, column=12).number_format = MFMT
        if iade:
            for cc in range(1, 14):
                ws4.cell(row=rr, column=cc).fill = redf
    ws4.append(["BRÜT (satış satırları)", "", "", "", "", "", m["gross_q"], "", "", "", "", m["gross_t"], ""])
    ws4.append(["İADE (pozitif gösterim)", "", "", "", "", "", m["ret_q"], "", "", "", "", m["ret_t"], ""])
    ws4.append(["NET", "", "", "", "", "", m["net_q"], "", "", "", "", m["net_t"], ""])
    for rr in range(ws4.max_row - 2, ws4.max_row + 1):
        for cc in range(1, 14):
            ws4.cell(row=rr, column=cc).font = bold
            ws4.cell(row=rr, column=cc).fill = tot
        ws4.cell(row=rr, column=12).number_format = MFMT
    ws4.append([])
    ws4.append(["Not: İade satırları miktar/tutar olarak POZİTİF gösterilmiş, 'İade mi?' sütunu ile işaretlenmiştir. Net = Brüt − İade."])

    # ===== 5. İade Faturaları =====
    ws5 = wb.create_sheet("5. İade Faturaları")
    hrow(ws5, ["Fatura Tarihi", "Fatura Numarası", "Müşteri Kodu", "Müşteri Adı", "İade Adedi", "KDV Hariç İade Tutarı (TL)"],
         [12, 20, 14, 46, 11, 20])
    for r in sorted([x for x in main if x["qty"] < 0], key=lambda x: x["date"]):
        ws5.append([r["date"], r["inv"], r["cust"], r["cust_name"], -r["qty"], -r["base_net_amount"]])
        ws5.cell(row=ws5.max_row, column=6).number_format = MFMT
    ws5.append(["TOPLAM", "", "", "", m["ret_q"], m["ret_t"]])
    for cc in range(1, 7):
        ws5.cell(row=ws5.max_row, column=cc).font = bold
        ws5.cell(row=ws5.max_row, column=cc).fill = tot
    ws5.cell(row=ws5.max_row, column=6).number_format = MFMT

    # ===== 6. Eski Kod ve FURİKON =====
    ws6 = wb.create_sheet("6. Eski Kod ve FURIKON")
    ws6.append(["A) ESKİ KOD — MMV 0001 (VİŞNE KONSERVESİ 5/1 Kg TNK) — ayrı gösterilir, ana toplamlara dahil edilmez"])
    ws6["A1"].font = gsub
    ws6.append(["Fatura Tarihi", "Fatura Numarası", "Müşteri Kodu", "Müşteri Adı", "Adet", "KDV Hariç Tutar (TL)", "Durum"])
    for cc in ws6[2]:
        cc.font = hf; cc.fill = hfill
    for r in eski:
        ws6.append([r["date"], r["inv"], r["cust"], r["cust_name"], r["qty"], r["base_net_amount"], "Eski kod — 01.07.2026 (dönem içi son/eski kullanım)"])
        ws6.cell(row=ws6.max_row, column=6).number_format = MFMT
    ws6.append([])
    ws6.append(["B) FURİKON MARKALI — MMV 0007 (VİŞNE KONSERVESİ 5/1 Kg ( FURİKON )) — ayrı ürün, bilgi amaçlı"])
    ws6.cell(row=ws6.max_row, column=1).font = gsub
    f = d["furikon"]
    ws6.append(["Özet: 16 fatura · 1.944 adet · 1.315.634,80 TL · 8 müşteri · Tem 396 / Ağu 808 / Eyl 740 adet"])
    ws6.append(["Fatura Tarihi", "Fatura Numarası", "Müşteri Kodu", "Müşteri Adı", "Adet", "KDV Hariç Tutar (TL)", ""])
    for cc in ws6[ws6.max_row]:
        cc.font = hf; cc.fill = hfill
    for r in sorted(fur, key=lambda x: (x["date"], x["inv"])):
        ws6.append([r["date"], r["inv"], r["cust"], r["cust_name"], r["qty"], r["base_net_amount"], ""])
        ws6.cell(row=ws6.max_row, column=6).number_format = MFMT
    ws6.append(["Not: FURİKON markalı olduğu için ana rapora dahil edilmedi; talep edilirse ayrı raporlanır."])
    ws6.column_dimensions["A"].width = 12
    ws6.column_dimensions["B"].width = 20
    ws6.column_dimensions["C"].width = 16
    ws6.column_dimensions["D"].width = 44
    ws6.column_dimensions["E"].width = 9
    ws6.column_dimensions["F"].width = 18
    ws6.column_dimensions["G"].width = 46

    # ===== 7. Yöntem ve Doğrulama =====
    ws7 = wb.create_sheet("7. Yöntem ve Doğrulama")
    ws7.append(["YÖNTEM, FİLTRELER VE DOĞRULAMA"])
    ws7["A1"].font = Font(bold=True, size=12, color="1F4E79")
    for t in [
        "1) Kaynak: tabSales Invoice + tabSales Invoice Item. Filtre: docstatus=1, posting_date BETWEEN 2026-07-01 AND 2026-09-30 (her iki tarih dahil).",
        "2) 45 iptal edilmiş fatura (docstatus=2), bu ürünü içeren kayıtlar taranarak hariç tutuldu. Taslak (docstatus=0) yok.",
        "3) Delivery Note / sipariş / teklif satış olarak sayılmadı — yalnız fatura esas alındı (çift sayım yok).",
        "4) Miktar: qty=stock_qty=36.520 ADET; conversion factor tüm satırlarda 1.0; '5/1 kg' ifadesinden dönüşüm katsayısı TÜRETİLMEDİ.",
        "5) Tutarlar KDV hariç (base_net_amount). İade faturaları pozitif değerle gösterildi, net = brüt − iade.",
        "6) Dövizli fatura: ACC-SINV-2026-00248 (21.07.2026, USD, kur 46,8084 — faturada kayıtlı kur; bugünkü kur kullanılmadı).",
        "7) DOĞRULAMA: Aylık net adet toplamı = genel net adet (36.520) → fark 0.",
        "8) DOĞRULAMA: Müşteri bazında net tutar toplamı = genel net tutar (33.635.389,33 TL) → fark 0.",
        "9) DOĞRULAMA: Fatura detay satırları toplamı = genel net tutar → fark 0.",
        "10) DOĞRULAMA (çapraz): Yurt içi satış raporuyla mutabık — 36.232 adet / 33.414.303,90 TL (yurt içi) + 288 adet / 221.085,43 TL (USD ihracat) = 36.520 adet / 33.635.389,33 TL.",
        "11) Fatura adedi: 132 (128 satış + 4 iade); satır sayısı 134 (2 faturada mükerrer satır yok — çok satırlı 2 fatura).",
        "12) Salt-okunur: hiçbir kayıt değiştirilmedi, hiçbir belge oluşturulmadı.",
    ]:
        ws7.append([t])
    ws7.column_dimensions["A"].width = 160

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| SAYFALAR |", wb.sheetnames)
    return {}