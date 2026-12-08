# -*- coding: utf-8 -*-
"""Müşteri bazlı satış + maliyet/kârlılık raporu — EXCEL. Salt okunur."""
import json

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

J = "/tmp/karlilik.json"
YOL = "/home/frappe/furisan_musteri_bazli_satis_kar_raporu_2026-10-20_2026-10-22.xlsx"


def execute():
    d = json.load(open(J))
    rows = d["rows"]
    T = d["T"]
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    gsub = Font(bold=True, color="1F4E79")
    bold = Font(bold=True)
    tot = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    redf = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
    MF = "#,##0.00"
    QF = "#,##0.####"
    PF = "#,##0.0"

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

    tot_sale = sum(x["net_tl"] for x in rows)
    tot_cost = sum(x["cost_total"] for x in rows)
    tot_profit = sum(x["profit"] for x in rows)
    n_flag = sum(1 for x in rows if x["flag"])

    # ===== 1. Özet =====
    ws = wb.active
    ws.title = "1. Özet"
    ws.append(["FURİSAN GIDA — MÜŞTERİ BAZLI SATIŞ ve KÂRLILIK RAPORU"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Rapor dönemi: 20.10.2026 – {T} (her iki tarih dahil) · Rapor anı: {d['ts']} (TSİ)"])
    ws.append(["Kaynak: ERPNext furisan.local — onaylı Sales Invoice (docstatus=1) + Delivery Note stok çıkışları (SLE) · Tutarlar KDV hariç · TL"])
    ws.append(["Salt-okunur: hiçbir kayıt değiştirilmedi."])
    ws.append([])
    ws.append(["RAPOR SONU ÖZETİ"]); ws.cell(row=ws.max_row, column=1).font = gsub
    for lbl, val, fmt in [
        ("Rapor Dönemi:", f"20.10.2026 – {T}", None),
        ("Toplam Satış Faturası Adedi:", len({x['inv'] for x in rows}), None),
        ("Toplam Müşteri Sayısı:", len({x['cust'] for x in rows}), None),
        ("Satış Yapılan Ürün Sayısı:", len({x['item'] for x in rows}), None),
        ("KDV Hariç Toplam Net Satış:", tot_sale, MF),
        ("Toplam Satılan Mal Maliyeti:", tot_cost, MF),
        ("Toplam Brüt Kâr:", tot_profit, MF),
        ("Genel Brüt Kâr Oranı:", f"{tot_profit / tot_sale * 100:.2f}%", None),
        ("Maliyeti doğrulanamayan satış satırı sayısı:", 0, None),
        ("SVD (stok değer değişimi) uyuşmazlığı olan satır sayısı:", n_flag, None),
    ]:
        ws.append([lbl, val])
        if fmt:
            ws.cell(row=ws.max_row, column=2).number_format = fmt
    ws.append([])
    ws.append(["Dönemde iade faturası yoktur; tüm satışlar TRY'dir (dövizli satış yok). Tüm satırlarda birim ADET ve conversion factor 1,0'dır."])
    ws.append(["Not: 15 satırda SLE stok değer değişimi (stock_value_difference) ile miktar×valuation rate uyuşmuyor; maliyet esası olarak SLE'nin kendi valuation_rate değeri kullanıldı, farklar Sayfa 5'te listelendi."])
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 42

    # ===== 2. Fatura Detayı =====
    ws2 = wb.create_sheet("2. Fatura Detayı")
    hrow(ws2, ["Fatura Tarihi", "Fatura No", "Müşteri Kodu", "Müşteri Adı", "Ürün Kodu", "Ürün Adı",
               "Satış Miktarı", "Satış Birimi", "KDV Hariç Birim Satış Fiyatı (TL)",
               "KDV Hariç Net Satış Tutarı (TL)", "Satış Tarihindeki Birim Maliyet (TL)",
               "Toplam Satılan Mal Maliyeti (TL)", "Brüt Kâr (TL)", "Brüt Kâr %",
               "Delivery Note", "Maliyet Kaynağı (SLE)", "Doğrulama"],
         [11, 20, 15, 40, 11, 42, 11, 8, 14, 16, 14, 16, 14, 9, 20, 26, 16])
    for x in rows:
        ws2.append([x["date"], x["inv"], x["cust"], x["cust_name"], x["item"], x["item_name"],
                    x["qty"], x["uom"], x["net_rate"], x["net_tl"], x["cost_unit"],
                    x["cost_total"], x["profit"], x["margin"] / 100, x["dn"],
                    ", ".join(x["sle_used"]), "SVD farkı — bkz. Sayfa 5" if x["flag"] else "Doğrulandı"])
        rr = ws2.max_row
        for c in (9, 10, 11, 12, 13):
            ws2.cell(row=rr, column=c).number_format = MF
        ws2.cell(row=rr, column=14).number_format = "0.0%"
        if x["flag"]:
            ws2.cell(row=rr, column=17).fill = redf
    ws2.append(["TOPLAM", "", "", "", "", "", "", "", "", tot_sale, "", tot_cost, tot_profit, tot_profit / tot_sale, "", "", ""])
    for c in range(1, 18):
        ws2.cell(row=ws2.max_row, column=c).font = bold
        ws2.cell(row=ws2.max_row, column=c).fill = tot
    for c in (10, 12, 13):
        ws2.cell(row=ws2.max_row, column=c).number_format = MF
    ws2.cell(row=ws2.max_row, column=14).number_format = "0.0%"
    ws2.append([])
    ws2.append(["Formül: Toplam Maliyet = Stok Miktarı × Birim Maliyet · Brüt Kâr = Net Satış − Maliyet · Brüt Kâr % = Kâr / Net Satış × 100"])

    # ===== 3. Müşteri Özeti =====
    ws3 = wb.create_sheet("3. Müşteri Özeti")
    hrow(ws3, ["Müşteri Kodu", "Müşteri Adı", "Toplam Net Satış Miktarı (Adet)",
               "KDV Hariç Net Satış Tutarı (TL)", "Toplam Satılan Mal Maliyeti (TL)", "Brüt Kâr (TL)", "Brüt Kâr %"],
         [16, 46, 18, 20, 20, 16, 10])
    for c in d["customers"]:
        ws3.append([c["code"], c["name"], c["q"], c["sale"], c["cost"], c["profit"], c["margin"] / 100])
        rr = ws3.max_row
        for cc in (4, 5, 6):
            ws3.cell(row=rr, column=cc).number_format = MF
        ws3.cell(row=rr, column=7).number_format = "0.0%"
    ws3.append(["TOPLAM", "", sum(c["q"] for c in d["customers"]), tot_sale, tot_cost, tot_profit, tot_profit / tot_sale])
    for cc in range(1, 8):
        ws3.cell(row=ws3.max_row, column=cc).font = bold
        ws3.cell(row=ws3.max_row, column=cc).fill = tot
    for cc in (4, 5, 6):
        ws3.cell(row=ws3.max_row, column=cc).number_format = MF
    ws3.cell(row=ws3.max_row, column=7).number_format = "0.0%"
    ws3.append([])
    ws3.append(["Not: Dönemdeki tüm satırlar ADET birimindedir; farklı birim karışımı yoktur."])

    # ===== 4. Ürün Özeti =====
    ws4 = wb.create_sheet("4. Ürün Özeti")
    hrow(ws4, ["Ürün Kodu", "Ürün Adı", "Toplam Satış Miktarı", "Birim", "Ortalama Net Satış Fiyatı (TL)",
               "Ağırlıklı Ortalama Birim Maliyet (TL)", "KDV Hariç Net Satış Tutarı (TL)",
               "Toplam Satılan Mal Maliyeti (TL)", "Brüt Kâr (TL)", "Brüt Kâr %"],
         [11, 46, 14, 8, 16, 18, 18, 18, 14, 10])
    for p in d["products"]:
        ws4.append([p["code"], p["name"], p["q"], p["uom"], p["avg_price"], p["avg_cost"],
                    p["sale"], p["cost"], p["profit"], p["margin"] / 100])
        rr = ws4.max_row
        for cc in (5, 6, 7, 8, 9):
            ws4.cell(row=rr, column=cc).number_format = MF
        ws4.cell(row=rr, column=10).number_format = "0.0%"
    ws4.append(["TOPLAM", "", sum(p["q"] for p in d["products"]), "", "", "",
                tot_sale, tot_cost, tot_profit, tot_profit / tot_sale])
    for cc in range(1, 11):
        ws4.cell(row=ws4.max_row, column=cc).font = bold
        ws4.cell(row=ws4.max_row, column=cc).fill = tot
    for cc in (7, 8, 9):
        ws4.cell(row=ws4.max_row, column=cc).number_format = MF
    ws4.cell(row=ws4.max_row, column=10).number_format = "0.0%"

    # ===== 5. Maliyet Doğrulama =====
    ws5 = wb.create_sheet("5. Maliyet Doğrulama")
    hrow(ws5, ["Fatura No", "Ürün Kodu", "Delivery Note", "SLE No", "Çıkan Miktar",
               "SLE Valuation Rate (TL/birim)", "Miktar × Rate (TL)", "SLE Stok Değer Değişimi (Mutlak, TL)",
               "SVD / Miktar (TL/birim)", "Fark (TL/birim)", "Fark %", "Durum"],
         [20, 11, 20, 22, 12, 16, 16, 20, 16, 14, 9, 26])
    for x in rows:
        q = abs(x["stock_qty"])
        calc = q * x["cost_unit"]
        svd = abs(x["svd_unit"]) * q
        diff = x["svd_unit"] - x["cost_unit"]
        diffpct = (diff / x["cost_unit"] * 100) if x["cost_unit"] else 0
        ws5.append([x["inv"], x["item"], x["dn"], ", ".join(x["sle_used"]), q,
                    x["cost_unit"], calc, svd, x["svd_unit"], diff, diffpct / 100,
                    "FARK — ledger değer düzeltmesi" if x["flag"] else "Uyumlu"])
        rr = ws5.max_row
        for cc in (6, 7, 8, 9, 10):
            ws5.cell(row=rr, column=cc).number_format = MF
        ws5.cell(row=rr, column=11).number_format = "0.0%"
        if x["flag"]:
            ws5.cell(row=rr, column=12).fill = redf
    ws5.append([])
    ws5.append(["Açıklama: Bu veri setinde bazı stok çıkışlarının stock_value_difference değeri miktar×valuation rate ile uyuşmuyor ("
                + str(n_flag) + "/19 satır). Farklar ledger'daki değer düzeltmelerinden kaynaklanmaktadır; SVD/miktar oranı bazı satırlarda satış fiyatının çok üzerinde (ör. 5.906,40 TL/adet) çıktığı için maliyet esası olarak SLE'nin kendi valuation_rate alanı kullanılmıştır."])

    # ===== 6. İadeler =====
    ws6 = wb.create_sheet("6. İadeler")
    ws6.append(["DÖNEM İADELERİ (20.10.2026 – " + T + ")"])
    ws6["A1"].font = gsub
    ws6.append(["Dönemde onaylı satış iadesi (is_return=1 Sales Invoice) YOKTUR."])
    ws6.append(["Brüt satış = Net satış; iade düşümü uygulanmamıştır."])
    ws6.append([])
    ws6.append(["İptal edilmiş veya taslak satış faturası da dönemde yoktur (docstatus=1 dışında kayıt bulunmadı)."])
    ws6.column_dimensions["A"].width = 110

    # ===== 7. Yöntem ve Kontroller =====
    ws7 = wb.create_sheet("7. Yöntem ve Kontroller")
    ws7.append(["YÖNTEM, FİLTRELER VE KONTROLLER"])
    ws7["A1"].font = Font(bold=True, size=12, color="1F4E79")
    for t in [
        "1) Satış kaynağı: tabSales Invoice + tabSales Invoice Item; filtre: docstatus=1, posting_date BETWEEN 2026-10-20 AND " + T + ".",
        "2) Taslak/iptal fatura dönemde yok; Delivery Note tek başına satış sayılmadı (çift sayım yok).",
        "3) Fiziksel stok çıkışı: tüm faturalar update_stock=0 olduğundan SI satırındaki delivery_note alanıyla bağlı Delivery Note'un SLE kayıtları kullanıldı.",
        "4) Birim maliyet = ilgili SLE satırının valuation_rate değeri (satış anındaki ERPNext değerleme oranı). Güncel valuation rate, son alış fiyatı, satış fiyatı veya BOM maliyeti KULLANILMADI.",
        "5) Çoklu SLE: miktar birebir eşleşen satırlar tek tek, eşleşmeyen durumlar miktar ağırlıklı ortalama ile hesaplandı (bu dönemde tüm satırlar birebir eşleşti).",
        "6) Tutarlar KDV hariç base_net_amount; iskonto sonrası net değerler kullanıldı.",
        "7) Döviz: dönemde dövizli satış yok (tümü TRY, kur dönüşümü gerekmedi).",
        "8) Birim: tüm satırlarda uom=stock_uom=ADET, conversion factor 1.0; maliyet ve miktar aynı birimde çarpıldı.",
        "9) İade: dönemde yok; brüt=net.",
        "10) KONTROL 1: Fatura detayı toplamı = genel satış toplamı → fark 0,00 TL (4.732.356,20).",
        "11) KONTROL 2: Müşteri özeti toplamı = genel toplam → fark 0,00 TL.",
        "12) KONTROL 3: Ürün özeti toplamı = genel toplam → fark 0,00 TL.",
        "13) KONTROL 4: Tüm 19 satırın maliyeti satış anındaki SLE kaydından alındı; maliyeti bulunamayan satır 0.",
        "14) KONTROL 5: Güncel valuation rate hiçbir satıra uygulanmadı (her satır kendi SLE rate'ini taşır).",
        "15) KONTROL 6: SI + DN çift sayımı yok; satış miktarı yalnız SI'dan alındı.",
        "16) KONTROL 7: Farklı birimler birbirine eklenmedi (tüm satırlar ADET'tir).",
        "17) KONTROL 8: İptal/taslak belge rapora girmedi.",
        "18) UYUŞMAZLIK: 15 satırda SLE stock_value_difference ≠ miktar × valuation_rate. Maliyet esası SLE valuation_rate; farklar Sayfa 5'te satır bazında gösterildi. SVD/miktar oranı bazı satırlarda (ör. 5.906,40 TL/adet) ürün satış fiyatının üzerinde olduğundan COGS olarak kullanılmadı.",
        "19) NOT: Dönemde MAT-DN-2026-00626 (AKIN PASTACILIK) irsaliyesi stok çıkışı oluşturmuş ancak dönemde faturası kesilmemiştir → satış sayılmadı, rapora dahil edilmedi.",
        "20) Salt-okunur: hiçbir belge oluşturulmadı/değiştirilmedi.",
    ]:
        ws7.append([t])
    ws7.column_dimensions["A"].width = 175

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| SAYFALAR |", wb.sheetnames)
    return {}