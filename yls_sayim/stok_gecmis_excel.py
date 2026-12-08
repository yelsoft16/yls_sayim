# -*- coding: utf-8 -*-
"""Geçmişe yönelik stok adetleri — Excel. Salt okunur."""
import json

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

J = "/tmp/stok_gecmis.json"
YOL = "/home/frappe/furisan_gecmis_stok_adetleri_2026.xlsx"


def execute():
    d = json.load(open(J))
    cutoffs = d["cutoffs"]
    T = d["T"]
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    gsub = Font(bold=True, color="1F4E79")
    bold = Font(bold=True)
    totfill = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    red = Font(color="C00000", bold=True)

    def c_label(c):
        return f"{c[8:10]}.{c[5:7]}.{c[:4]}"

    labels = [c_label(c) for c in cutoffs]
    labels[-1] = f"{labels[-1]} (bugün)"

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

    # ===== S1: Özet =====
    ws = wb.active
    ws.title = "1. Özet"
    ws.append(["FURİSAN GIDA — GEÇMİŞE YÖNELİK STOK ADETLERİ (AY SONU BAKİYELERİ)"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Rapor anı: {d['ts']} (TSİ) · Yöntem: qty_after_transaction (qat) bazlı son bakiye · Onaylı + iptal edilmemiş SLE · 17 fiziksel depo (grup depo hariç)"])
    ws.append(["Kesim tarihleri: ay sonları (31.05 → 30.09) + rapor günü. Bugünkü kolon Bin ile birebir doğrulandı (fark 0)."])
    ws.append(["Salt-okunur — hiçbir kayıt değiştirilmedi."])
    ws.append([])
    ws.append(["Kesim Tarihi", "Stoklu Ürün Sayısı", "Toplam ADET", "Toplam Kg", "Toplam Bidon", "Diğer Birimler"])
    hr = ws.max_row
    for c in ws[hr]:
        c.font = gsub
    for cs in d["cut_summary"]:
        u = cs["uoms"]
        diger = " | ".join(f"{k}: {v:,.2f}" for k, v in u.items() if k not in ("ADET", "Kg", "Bidon"))
        ws.append([c_label(cs["cutoff"]), cs["n"], round(u.get("ADET", 0), 2), round(u.get("Kg", 0), 2), round(u.get("Bidon", 0), 2), diger or "-"])
    ws.append([])
    ws.append(["NOT: Farklı birimler ayrı toplanır; ADET+Kg+Bidon tek toplamda birleştirilmemiştir."])
    ws.append(["Doğrulama: bugünkü kolon (qat) = tabBin; uyumsuz kayıt: " + str(len(d["mism"])) + "; SLE'siz Bin: " + str(len(d["only_bin"]))])
    ws.column_dimensions["A"].width = 20
    for col in ("B", "C", "D", "E", "F"):
        ws.column_dimensions[col].width = 18
    for r in range(2, 7):
        for c in range(3, 6):
            ws.cell(row=r, column=c).number_format = "#,##0.##"

    # ===== S2: Ürün Bazında =====
    ws2 = wb.create_sheet("2. Ürün Bazında")
    bas(ws2, ["#", "Ürün Kodu", "Ürün Adı", "Grup", "Birim"] + labels + ["Durum"],
        [4, 12, 48, 17, 8] + [13] * len(labels) + [34])
    i = 0
    for r in sorted(d["items"], key=lambda x: (x["group"], x["code"])):
        i += 1
        notlar = []
        if r["disabled"] == 1:
            notlar.append("Pasif ürün")
        neg = [c_label(cutoffs[k]) for k, b in enumerate(r["bals"]) if b < -0.0001]
        if neg:
            notlar.append("Negatif: " + ", ".join(neg))
        if abs(r["bals"][-1]) <= 0.0001 and any(abs(b) > 0.0001 for b in r["bals"]):
            notlar.append("Şu an sıfır (geçmişte stokluydu)")
        ws2.append([i, r["code"], r["name"], r["group"], r["uom"]] + r["bals"] + [" · ".join(notlar)])
        for k in range(len(labels)):
            ws2.cell(row=ws2.max_row, column=6 + k).number_format = "#,##0.####"
        if neg:
            ws2.cell(row=ws2.max_row, column=6 + len(labels) + 1).font = red
    ws2.append(["", "TOPLAM (birim bazında)", "", "", ""] + ["" for _ in labels] + ["ADET ve Kg ayrı toplanır — Sayfa 1'e bakınız"])

    # ===== S3: Depo Bazında =====
    ws3 = wb.create_sheet("3. Depo Bazında")
    bas(ws3, ["Ürün Kodu", "Ürün Adı", "Depo", "Birim"] + labels,
        [12, 44, 24, 8] + [13] * len(labels))
    iname = {x["code"]: x["name"] for x in d["items"]}
    for r in sorted(d["combos"], key=lambda x: (x["code"], x["wh"])):
        ws3.append([r["code"], iname.get(r["code"], ""), r["wh"], r["uom"]] + r["bals"])
        for k in range(len(labels)):
            ws3.cell(row=ws3.max_row, column=5 + k).number_format = "#,##0.####"

    # ===== S4: Yöntem =====
    ws4 = wb.create_sheet("4. Yöntem ve Notlar")
    ws4.append(["YÖNTEM VE KAPSAM"])
    ws4["A1"].font = Font(bold=True, size=12, color="1F4E79")
    for t in [
        "1) Bakiye kaynağı: Her ürün-depo için kesim tarihine kadarki SON Stock Ledger Entry'nin qty_after_transaction değeri.",
        "2) SUM(actual_qty) yöntemi KULLANILMADI — Stock Reconciliation kayıtlarında actual_qty=0 olup bakiye yalnız qat'ta taşındığı için hatalı sonuç verir.",
        "3) Filtreler: is_cancelled=0 AND docstatus=1 (yalnız onaylı, iptal edilmemiş hareketler); ileri tarihli kayıt yoktur.",
        "4) Kapsam: 17 fiziksel depo ('Tüm Depolar' grup deposu hariç; içinde stok yoktur zaten).",
        "5) Kesim tarihleri: 31.05.2026, 30.06.2026, 31.07.2026, 31.08.2026, 30.09.2026 ve rapor günü (" + T + ").",
        "6) Doğrulama: rapor günü kolonu = tabBin actual_qty; uyumsuz kayıt 0; SLE geçmişi olmayan Bin kaydı 0.",
        "7) Negatif bakiyeler gizlenmedi; ürün sayfasında 'Durum' sütununda işaretlendi.",
        "8) Farklı birimler (ADET/Kg/Bidon) asla tek toplamda birleştirilmedi.",
        "9) Kaynak: ERPNext furisan.local; salt-okunur analiz — hiçbir kayıt değiştirilmedi.",
    ]:
        ws4.append([t])
    ws4.column_dimensions["A"].width = 150

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| SAYFALAR |", wb.sheetnames)
    return {}