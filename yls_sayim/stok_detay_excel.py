# -*- coding: utf-8 -*-
"""Detaylı Stok Miktar ve Maliyet Raporu — Excel üretimi. Salt okunur."""
import json

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

J = "/tmp/stok_detay.json"
YOL = "/home/frappe/furisan_detayli_stok_miktar_maliyet_raporu.xlsx"

GRUP_SIRA = ["MAMUL", "YARI MAMUL", "YARDIMCI HAMMADDE", "AMBALAJ"]


def execute():
    d = json.load(open(J))
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)
    gsub = Font(bold=True, color="1F4E79")
    totfill = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    red = Font(color="C00000", bold=True)

    def bas(ws, cols, widths=None):
        ws.append(cols)
        for c in ws[1]:
            c.font = hf
            c.fill = hfill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if widths:
            for i, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"

    def fmt_wh(whs):
        return " | ".join(f"{w[0].replace(' - FURISAN','')}: {w[1]:,.4f}".rstrip("0").rstrip(".") for w in whs)

    def aciklama(r):
        n = []
        if r["disabled"] == 1:
            n.append("Pasif ürün")
        if r["qty"] < -0.0001:
            n.append("NEGATİF STOK")
        if r["qty"] > 0.0001 and abs(r["val"]) < 0.01:
            n.append("Maliyet değeri yok (stok değeri 0)")
        if abs(r["qty"]) <= 0.0001 and abs(r["val"]) > 0.01:
            n.append(f"ANOMALİ: miktar 0, değer {r['val']:,.2f} TL")
        if r["code"] == "MML 0006":
            n.append("DİKKAT: 05.10.2026 üretim girişindeki anormal maliyet (1.170.387,86 TL/adet) değerlemeyi şişirdi; ERPNext kayıtlı değeri esas alındı — kontrol önerilir")
        if r["code"] in ("YMM 0005", "YMM 0009"):
            n.append("Değerleme farkı: miktar×rate ≠ kayıtlı değer (miktar 0); kayıtlı değer esas alındı")
        return " · ".join(n)

    # ===== S1: Yönetici Özeti =====
    ws = wb.active
    ws.title = "1. Yönetici Özeti"
    ws.append(["FURİSAN GIDA — DETAYLI STOK MİKTAR VE MALİYET RAPORU"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Stok tarihi ve saati: {d['ts']} (TSİ) · Şirket: {d['company']} · Para birimi: {d['cur']}"])
    ws.append(["Kaynak: ERPNext tabBin (fiziksel depolar; grup depo hariç). Yalnız onaylı hareketler dahil; ileri tarihli hareket yok."])
    ws.append(["Salt-okunur — hiçbir kayıt değiştirilmedi."])
    ws.append([])
    ws.append(["## GENEL ÖZET"])
    ws.cell(row=ws.max_row, column=1).font = bold
    ws.append(["Stok Grubu (Rapor)", "Toplam Stok Maliyeti (TL)", "Ürün Çeşidi", "Pozitif", "Sıfır", "Negatif"])
    hr = ws.max_row
    for c in ws[hr]:
        c.font = gsub
    genel = 0.0
    for g in GRUP_SIRA:
        v = d["groups"][g]
        genel += v["total_value"]
        ws.append([g, round(v["total_value"], 2), v["n_total"], v["n_pos"], v["n_zero"], v["n_neg"]])
    ws.append(["GENEL STOK MALİYETİ (4 GRUP)", round(genel, 2),
               sum(d["groups"][g]["n_total"] for g in GRUP_SIRA),
               sum(d["groups"][g]["n_pos"] for g in GRUP_SIRA),
               sum(d["groups"][g]["n_zero"] for g in GRUP_SIRA),
               sum(d["groups"][g]["n_neg"] for g in GRUP_SIRA)])
    for c in ws[ws.max_row]:
        c.font = bold
        c.fill = totfill
    ws.append([])
    ws.append(["KONTROL: 4 grup SQL toplamı", round(d["checks"]["sql_total"], 2)])
    ws.append(["KONTROL: Rapor toplamı", round(d["checks"]["report_total"], 2)])
    ws.append(["KONTROL: Fark", round(d["checks"]["total_diff"], 2)])
    ws.append(["Mükerrer ürün kodu", d["checks"]["dup"]])
    ws.append([])
    ws.append(["## KAPSAM NOTU — dört gruba girmeyen değerli stoklar (genel toplama DAHİL EDİLMEDİ)"])
    ws.cell(row=ws.max_row, column=1).font = red
    for g, v in d["other_groups"].items():
        if v["total_value"] > 0.01 or v["n_act"] > 0:
            ws.append([f"{g} (ERP grubu)", round(v["total_value"], 2), f"{v['n_act']} stoklu kalem"])
    ws.append(["NOT: HAMMADDE (meyve hammaddeleri) ve Raw Material gruplarındaki 13,1M TL değerindeki stok bu raporun 4 grubuna dahil değildir; talep edilirse ayrı mutabakat yapılır."])
    ws.column_dimensions["A"].width = 60
    ws.column_dimensions["B"].width = 24
    for col in ("C", "D", "E", "F"):
        ws.column_dimensions[col].width = 11

    # ===== S2: Ana Detay Rapor =====
    ws2 = wb.create_sheet("2. Ana Detay Rapor")
    bas(ws2, ["Stok Ana Grubu", "Alt Stok Grubu", "Ürün Kodu", "Ürün Adı", "Stok Birimi",
              "Mevcut Miktar", "Birim Maliyet (TL)", "Toplam Stok Maliyeti (TL)", "Bulunduğu Depolar", "Açıklama"],
        [17, 15, 12, 46, 10, 13, 16, 18, 46, 60])
    main = d["main"]
    for g in GRUP_SIRA:
        gl = sorted([r for r in main if r["ana"] == g], key=lambda x: (x["name"].upper(), x["code"]))
        if not gl:
            continue
        ws2.append([g, "", "", "", "", None, None, None, "", ""])
        rc = ws2.max_row
        ws2.cell(row=rc, column=1).font = gsub
        gsum = 0.0
        for r in gl:
            gsum += r["val"]
            rm = "Bulunamadı (stok değeri 0)" if (r["qty"] > 0.0001 and abs(r["val"]) < 0.01) else (round(r["rate"], 6) if r["rate"] is not None else "Bulunamadı")
            ws2.append([g, r["alt"], r["code"], r["name"], r["uom"],
                        round(r["qty"], 4), rm, round(r["val"], 2), fmt_wh(r["whs"]), aciklama(r)])
            if isinstance(rm, float):
                ws2.cell(row=ws2.max_row, column=7).number_format = "#,##0.######"
            ws2.cell(row=ws2.max_row, column=8).number_format = "#,##0.00"
            ws2.cell(row=ws2.max_row, column=6).number_format = "#,##0.####"
            if r["qty"] < -0.0001 or (abs(r["qty"]) <= 0.0001 and abs(r["val"]) > 0.01):
                ws2.cell(row=ws2.max_row, column=10).font = red
        # grup ara toplamı
        ws2.append([f"{g} TOPLAMI", "", "", f"({len(gl)} kalem)", "", None, None, round(gsum, 2), "", ""])
        for c in ws2[ws2.max_row]:
            c.font = bold
            c.fill = totfill
        ws2.cell(row=ws2.max_row, column=8).number_format = "#,##0.00"
    # genel toplam
    ws2.append(["GENEL TOPLAM", "", "", f"({len(main)} kalem)", "", None, None, round(sum(r['val'] for r in main), 2), "", ""])
    for c in ws2[ws2.max_row]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    ws2.cell(row=ws2.max_row, column=8).number_format = "#,##0.00"

    # ===== S3: Grup Özetleri =====
    ws3 = wb.create_sheet("3. Grup Özetleri")
    bas(ws3, ["Stok Grubu", "ERP Item Group", "Toplam Ürün Çeşidi", "Pozitif Stoklu", "Sıfır Stoklu",
              "Negatif Stoklu", "Toplam Stok Maliyeti (TL)", "Not"],
        [19, 17, 14, 12, 11, 12, 20, 52])
    notes = {
        "MAMUL": "Ana raporda 49 stoklu kalem; sıfır stoklular Sayfa 5'te",
        "YARI MAMUL": "YMM 0005 (miktar 0, değer 16.594,65 TL) ve YMM 0009 anomalileri Sayfa 4'te",
        "YARDIMCI HAMMADDE": "1 negatif (YMV 0002); 119 sıfır stoklu kalem",
        "AMBALAJ": "3 negatif: AMB 0009, AMB 0018, AMB 0114",
    }
    for g in GRUP_SIRA:
        v = d["groups"][g]
        ws3.append([g, v["erp"], v["n_total"], v["n_pos"], v["n_zero"], v["n_neg"], round(v["total_value"], 2), notes.get(g, "")])
    ws3.append(["GENEL", "", sum(d["groups"][g]["n_total"] for g in GRUP_SIRA),
                sum(d["groups"][g]["n_pos"] for g in GRUP_SIRA),
                sum(d["groups"][g]["n_zero"] for g in GRUP_SIRA),
                sum(d["groups"][g]["n_neg"] for g in GRUP_SIRA),
                round(sum(d["groups"][g]["total_value"] for g in GRUP_SIRA), 2), ""])
    for c in ws3[ws3.max_row]:
        c.font = bold
        c.fill = totfill
    ws3.cell(row=ws3.max_row, column=7).number_format = "#,##0.00"
    for r in range(2, ws3.max_row):
        ws3.cell(row=r, column=7).number_format = "#,##0.00"

    # ===== S4: Kontrol Listeleri =====
    ws4 = wb.create_sheet("4. Kontrol Listeleri")
    bas(ws4, ["#", "Kontrol", "Ürün Kodu", "Ürün Adı", "Grup", "Birim", "Miktar", "Değer (TL)", "Depolar", "Açıklama"],
        [4, 24, 12, 44, 15, 8, 13, 14, 34, 62])
    i = 0
    ws4.append(["", "NEGATİF STOKLAR (dört grup)", "", "", "", "", "", "", "", "Negatif miktar gizlenmedi; olduğu gibi gösterildi"])
    ws4.cell(row=ws4.max_row, column=2).font = red
    for r in d["lists"]["negatives"]:
        i += 1
        ws4.append([i, "Negatif stok", r["code"], r["name"], r["group"], r["uom"], r["qty"], r["val"], fmt_wh(r["whs"]), "Negatif bakiye — sevk/sayım kaynaklı; kontrol önerilir"])
    ws4.append(["", "", "", "", "", "", None, None, "", ""])
    ws4.append(["", "MALİYET DEĞERİ OLMAYAN STOKLAR (miktar var, stok değeri 0)", "", "", "", "", "", "", "", "Birim maliyet 'Bulunamadı' olarak işaretlendi"])
    ws4.cell(row=ws4.max_row, column=2).font = bold
    for r in d["lists"]["no_cost"]:
        i += 1
        ws4.append([i, "Maliyetsiz", r["code"], r["name"], r["group"], r["uom"], r["qty"], r["val"], fmt_wh(r["whs"]), "Stok değeri 0 TL — faturasız giriş / değerleme yapılmamış"])
    ws4.append(["", "", "", "", "", "", None, None, "", ""])
    ws4.append(["", "ANOMALİ: MİKTAR 0 AMA DEĞER VAR", "", "", "", "", "", "", "", ""])
    ws4.cell(row=ws4.max_row, column=2).font = red
    for r in d["lists"]["anomaly_value"]:
        i += 1
        ws4.append([i, "Anomali", r["code"], r["name"], r["group"], r["uom"], r["qty"], r["val"], fmt_wh(r["whs"]), "Miktar 0, kayıtlı stok değeri ≠ 0 — değerleme kalıntısı"])
    ws4.append(["", "", "", "", "", "", None, None, "", ""])
    ws4.append(["", "PASİF ÜRÜNLER (stoklu veya değerli)", "", "", "", "", "", "", "", ""])
    ws4.cell(row=ws4.max_row, column=2).font = bold
    if d["lists"]["passive_stock"]:
        for r in d["lists"]["passive_stock"]:
            i += 1
            ws4.append([i, "Pasif ürün", r["code"], r["name"], r["group"], r["uom"], r["qty"], r["val"], fmt_wh(r["whs"]), "Pasif ürün — stok/değer mevcut"])
    else:
        ws4.append(["", "", "", "", "", "", None, None, "", "Stoklu pasif ürün bulunamadı (kontrol edildi)"])
    ws4.append(["", "", "", "", "", "", None, None, "", ""])
    ws4.append(["", "DEĞERLEME FARKI / ŞÜPHELİ DEĞERLEME", "", "", "", "", "", "", "", ""])
    ws4.cell(row=ws4.max_row, column=2).font = red
    ws4.append(["+", "Değerleme farkı", "YMM 0005", "BİBER SALAMURA", "YARI MAMÜL", "Bidon", 0, 16594.65, "Sevkiyat - FURISAN", "Miktar 0; kayıtlı değer 16.594,65 TL (miktar×rate=0) — kayıtlı değer esas alındı"])
    ws4.append(["+", "Değerleme farkı", "YMM 0009", "ŞEFTALİ ŞURUBU", "YARI MAMÜL", "Kg", 183.1, -3444.33, "Uretim Depo - FURISAN: 183,1 | Sevkiyat: 0", "Sevkiyat deposunda miktar 0 ama değer -5.200,90 TL; toplam değer miktar×rate'ten farklı — kayıtlı değer esas alındı"])
    ws4.append(["+", "Değerleme anomalisi", "MML 0006", "MEYVELİ DOLGU PARÇACIKLI ELMA 6 KG.PLS", "MAMÜL", "ADET", 639, 306757166.14, "Sevkiyat - FURISAN: 639", "05.10.2026 MAT-STE-2026-00752 üretim girişinde incoming rate 1.170.387,86 TL/adet (normal ~150-350 TL) — stok değeri 306,8M TL'ye şişti; ERPNext kayıtlı değeri esas alındı; fiyat/maliyet kontrolü ÖNERİLİR"])
    ws4.append(["", "", "", "", "", "", None, None, "", ""])
    ws4.append(["", "Bin İÇİ TUTARSIZLIK (miktar×rate ≠ kayıtlı değer)", "", "", "", "", "", "", "", f"{d['checks']['bin_rate_mismatch']} kayıt (fiziksel depolar)"])
    for x in d["checks"]["bin_rate_mismatch_list"]:
        i += 1
        ws4.append([i, "Bin tutarsız", x["item"], "", "", "", x["q"], x["val"], x["wh"], f"miktar×rate={x['q'] * x['rate']:,.2f} ≠ kayıtlı {x['val']:,.2f} (fark {x['diff']:,.2f})"])
    for r in range(2, ws4.max_row + 1):
        for c in (7, 8):
            ws4.cell(row=r, column=c).number_format = "#,##0.####"

    # ===== S5: Sıfır Stoklu Ürünler =====
    ws5 = wb.create_sheet("5. Sıfır Stoklu Ürünler")
    bas(ws5, ["#", "Stok Ana Grubu", "Ürün Kodu", "Ürün Adı", "Birim", "Depo Kayıtları", "Durum"],
        [4, 17, 12, 52, 10, 10, 40])
    i = 0
    for g in GRUP_SIRA:
        gl = sorted([r for r in d["zero"] if r["ana"] == g], key=lambda x: (x["name"].upper(), x["code"]))
        if not gl:
            continue
        ws5.append(["", g, "", f"({len(gl)} kalem)", "", "", ""])
        ws5.cell(row=ws5.max_row, column=2).font = gsub
        for r in gl:
            i += 1
            nb = r.get("nb", 0)
            ws5.append([i, g, r["code"], r["name"], r["uom"], f"{nb} depo kaydı" if nb else "kayıt yok",
                        "Sıfır stok" + (" · Pasif ürün" if r["disabled"] == 1 else "")])
    for r in range(2, ws5.max_row + 1):
        if ws5.cell(row=r, column=7).value and "Pasif" in str(ws5.cell(row=r, column=7).value):
            ws5.cell(row=r, column=7).font = Font(color="B8860B")

    # ===== S6: Kapsam Dışı Gruplar =====
    ws6 = wb.create_sheet("6. Kapsam Dışı Gruplar")
    bas(ws6, ["ERP Grup", "Ürün Kodu", "Ürün Adı", "Birim", "Miktar", "Değer (TL)", "Not"],
        [16, 12, 46, 10, 13, 16, 48])
    for g, v in d["other_groups"].items():
        if not v["items"]:
            continue
        ws6.append([g, "", f"({len(v['items'])} stoklu kalem)", "", None, round(v["total_value"], 2),
                    "4 gruba dahil değil — bilgi amaçlı"])
        ws6.cell(row=ws6.max_row, column=1).font = gsub
        for r in sorted(v["items"], key=lambda x: -x["val"]):
            ws6.append([g, r["code"], r["name"], r["uom"], round(r["qty"], 4), round(r["val"], 2), ""])
    ws6.append([])
    ws6.append(["ÖZEL NOT", "", "YRD 0057 - VİŞNE PÜRE (TİCARİ MAL) YARDIMCI HAMMADDE grubundadır (470 Kg, 75.355,10 TL) — 'ticari mal' ibaresi adında olsa da ERP grubu gereği rapora dahildir.", "", "", None, None, ""])
    for r in range(2, ws6.max_row + 1):
        for c in (5, 6):
            ws6.cell(row=r, column=c).number_format = "#,##0.####"

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| SAYFA |", wb.sheetnames)
    return {}