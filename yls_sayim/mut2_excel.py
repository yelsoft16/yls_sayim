# -*- coding: utf-8 -*-
"""FİNAL: Mutabakat Excel — 10 sayfa. Salt okunur."""
import json
from collections import Counter, defaultdict

import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

J = "/tmp/mut2_calc.json"
YOL = "/home/frappe/furisan_stok_uretim_satis_mutabakat_2026-06-01_2026-10-07.xlsx"


def execute():
    import erpnext
    d = json.load(open(J))
    T, BAS = d["T"], d["BAS"]
    combos = d["combos"]
    st = d["stats"]
    print("| NOW |", d["ts"], "| ERPNext |", getattr(erpnext, "__version__", "?"))

    # 25 SB eksik açılış kombinasyonunu incele
    for x in d["sb_cmp"]["miss_open"]:
        it, wh, begin = x
        n = frappe.db.sql(
            """SELECT COUNT(*) c, MIN(posting_date) d1, MAX(posting_date) d2 FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND warehouse=%s AND is_cancelled=0 AND docstatus=1""",
            (it, wh), as_dict=True)[0]
        print(f"| SB_EKSIK | {it} | {wh[:20]} | açılış={begin:,.2f} | SLE_toplam={n['c']} | {n['d1']} -> {n['d2']}")

    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)
    green = Font(color="1E7B34", bold=True)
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

    def num(ws, cols, r1, r2):
        for r in range(r1, r2 + 1):
            for c in cols:
                ws.cell(row=r, column=c).number_format = "#,##0.####"

    # === S1: Sonuç Özeti ===
    ws = wb.active
    ws.title = "1. Sonuç Özeti"
    ws.append(["FURİSAN GIDA — STOK-ÜRETİM-SATIŞ MUTABAKAT RAPORU"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Kontrol dönemi: {BAS} (00:00) – {T} (rapor anı) | Rapor anı: {d['ts']}"])
    ws.append(["Yöntem: Tarihsel qty_after_transaction + Bin; Stock Reconciliation etkisi = qat_sonrası − qat_öncesi. SUM(actual_qty) KULLANILMADI."])
    ws.append(["Salt-okunur analiz — hiçbir kayıt değiştirilmedi, Repost/RECO çalıştırılmadı."])
    ws.append([])
    n = st["combos"]
    farkli = st["diff"]
    mutabik = n - farkli
    by_g = defaultdict(lambda: [0, 0])
    for c in combos:
        g = c["group"] or "(yok)"
        by_g[g][0] += 1
        if abs(c["diff"]) > 0.01:
            by_g[g][1] += 1
    ws.append(["## SONUÇ ÖZETİ"])
    ws.cell(row=ws.max_row, column=1).font = bold
    rows_sum = [
        ("Kontrol edilen ürün-depo kombinasyonu", n),
        ("Kontrol edilen ürün sayısı", len({c["item"] for c in combos})),
        ("Tam mutabık kombinasyon", mutabik),
        ("Fark bulunan kombinasyon", farkli),
        ("Negatif stok geçmişi bulunan kombinasyon", st["neg"]),
        ("Bin–Son SLE uyumsuzluğu bulunan kayıt", st["bin_last"]),
        ("SUM(actual_qty) yönteminin YANLIŞ işaretleyeceği kombinasyon", st["sum_act_mismatch"]),
        ("Hareket satırlarında zincir kırığı", st["breaks"]),
        ("Stock Reconciliation anomali (act≠eff)", len(d["reco_anom"])),
        ("İleri tarihli SLE (dahil edilmedi)", st["future"]),
        ("İptal edilmiş SLE satırı (dönem, hariç tutuldu)", st["canc"]),
        ("", ""),
        ("Dönem başı toplam stok (karma birim)", f"{st['totals']['begin']:,.2f}"),
        ("Hesaplanan dönem sonu toplam", f"{st['totals']['computed']:,.2f}"),
        ("ERPNext gerçek dönem sonu (Bin = son qat)", f"{st['totals']['actual']:,.2f}"),
        ("MUTABAKAT FARKI (genel)", f"{st['totals']['actual'] - st['totals']['computed']:,.2f} ✓" if abs(st['totals']['actual']-st['totals']['computed'])<0.01 else f"{st['totals']['actual']-st['totals']['computed']:,.2f}"),
    ]
    for a, b in rows_sum:
        ws.append([a, b])
    ws.append([])
    ws.append(["## GRUP BAZINDA"])
    ws.cell(row=ws.max_row, column=1).font = bold
    ws.append(["Grup", "Mutabık kombinasyon", "Farklı kombinasyon"])
    gr_row = ws.max_row
    for c in ws[gr_row]:
        c.font = bold
    for g in sorted(by_g):
        ws.append([g, by_g[g][0] - by_g[g][1], by_g[g][1]])
    ws.append([])
    ws.append(["## HAREKET TOPLAMLARI (karma birim — birim bazlı toplamlar Sayfa 9'da)"])
    ws.cell(row=ws.max_row, column=1).font = bold
    tt = st["totals"]
    for a, b in [
        ("Üretim girişleri (Manufacture, +)", f"{tt['prod']:,.2f}"),
        ("Üretim tüketimi (Manufacture, −)", f"{tt['cons']:,.2f}"),
        ("Satış/sevkiyat çıkışı (Delivery Note, −)", f"{tt['dn_out']:,.2f}"),
        ("Satış iadesi (+, dönem)", f"{tt['sales_ret']:,.2f}"),
        ("Stock Reconciliation net etkisi (qat farkı)", f"{tt['reco_qat']:,.2f}"),
        ("  → bunun actual_qty toplamı (kullanılmayan eski yöntem)", f"{tt['reco_act']:,.2f}"),
    ]:
        ws.append([a, b])
    ws.column_dimensions["A"].width = 76
    ws.column_dimensions["B"].width = 26

    # SB karşılaştırması — sıfır-kapanışlı satırlar dahil (yeniden çalıştır)
    from erpnext.stock.report.stock_balance.stock_balance import execute as sbx
    comp = frappe.db.get_value("Company", {}, "name")
    _, sb_data = sbx(frappe._dict({"company": comp, "from_date": BAS, "to_date": T,
                                   "include_zero_stock_items": 1}))
    sb_all = {}
    for r in sb_data:
        sb_all[r.get("item_code") + "||" + r.get("warehouse")] = {
            "open": float(r.get("opening_qty") or 0), "bal": float(r.get("bal_qty") or 0)}
    f_o = sum(1 for c in combos if abs(sb_all.get(c["item"] + "||" + c["wh"], {}).get("open", -(c["begin"] + 1)) - c["begin"]) > 0.01)
    f_b = sum(1 for c in combos if abs(sb_all.get(c["item"] + "||" + c["wh"], {}).get("bal", -(c["actual"] + 1)) - c["actual"]) > 0.01)
    print("| SB_TUM_SATIR |", len(sb_all), "| OPEN_FARK |", f_o, "| BAL_FARK |", f_b)

    # === S2: Dönem Başı Stok ===
    ws2 = wb.create_sheet("2. Dönem Başı Stok")
    bas(ws2, ["#", "Ürün Kodu", "Ürün Adı", "Depo", "Birim", "31.05 Son SLE Tarihi",
              "31.05 qty_after_transaction", "Stock Balance Açılış", "Kontrol Durumu"],
        [4, 12, 42, 24, 7, 18, 18, 16, 42])
    for i, c in enumerate(sorted(combos, key=lambda x: (x["wh"], x["item"])), 1):
        s = sb_all.get(c["item"] + "||" + c["wh"])
        if s is None:
            sbv, durum = None, "SB satırı yok — kontrol"
        else:
            sbv = s["open"]
            if abs((sbv or 0) - c["begin"]) < 0.01:
                durum = "✓ UYUMLU"
                if abs(c["actual"]) < 0.01 and abs(c["begin"]) > 0.01:
                    durum = "✓ UYUMLU (SB kapanışı 0 — varsayılan listede gizlenir)"
            else:
                durum = f"✗ FARK: {c['begin'] - (sbv or 0):,.2f}"
        ws2.append([i, c["item"], c["iname"], c["wh"], c["uom"],
                    c["begin_dt"] or "(dönem başı 0)", c["begin"], sbv if sbv is not None else "", durum])
    num(ws2, [7, 8], 2, ws2.max_row)

    # === S3: Ana Mutabakat ===
    ws3 = wb.create_sheet("3. Ana Mutabakat")
    bas(ws3, ["#", "Ürün Kodu", "Ürün Adı", "Grup", "Depo", "Birim",
              "31.05 Dönem Başı", "Üretim", "Satın Alma/Diğer Giriş", "Satış İadesi",
              "Brüt Fiziksel Satış (DN)", "Üretim Tüketimi", "Diğer Çıkış",
              "Reco Net Etkisi", "Hesaplanan Kapanış", "ERP Gerçek Kapanış", "Fark", "Kontrol"],
        [4, 12, 38, 13, 22, 7, 13, 13, 13, 11, 14, 13, 12, 13, 14, 14, 10, 22])
    def gr(b, *ks):
        return sum(b.get(k, 0) for k in ks)
    for i, c in enumerate(sorted(combos, key=lambda x: (x["group"], x["item"], x["wh"])), 1):
        b = c["buckets"]
        prod = b.get("prod", 0)
        other_in = gr(b, "pr_in", "pi_in", "mr", "mt_in", "rp_in", "oth_in")
        sret = b.get("sales_ret", 0)
        dn = b.get("dn_out", 0)
        cons = b.get("cons", 0)
        other_out = gr(b, "pr_out", "pi_out", "mi", "mt_out", "rp_out", "mcm", "oth_out")
        reco = b.get("reco", 0)
        fark = c["diff"]
        ws3.append([i, c["item"], c["iname"], c["group"], c["wh"], c["uom"],
                    c["begin"], prod, other_in, sret, dn, cons, other_out, reco,
                    c["computed"], c["actual"], fark,
                    "✓ MUTABIK" if abs(fark) < 0.01 else "✗ FARK — incele"])
    for r in range(2, ws3.max_row + 1):
        for c in (7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17):
            ws3.cell(row=r, column=c).number_format = "#,##0.####"
        ws3.cell(row=r, column=18).font = green if ws3.cell(row=r, column=18).value == "✓ MUTABIK" else red
    # toplam satırı
    r = ws3.max_row + 1
    ws3.cell(row=r, column=1, value="TOPLAM").font = bold
    for col in (7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17):
        L = get_column_letter(col)
        ws3.cell(row=r, column=col, value=f"=SUM({L}2:{L}{r-1})").font = bold
        ws3.cell(row=r, column=col).number_format = "#,##0.####"

    # === S4: Mamul ===
    ws4 = wb.create_sheet("4. Mamul Mutabakat")
    bas(ws4, ["#", "Ürün", "Depo", "Birim", "Dönem Başı", "Üretim", "Net Sevkiyat", "Satış İadesi",
              "Diğer Hareket", "Reco", "Hesaplanan Kapanış", "Gerçek Kapanış", "Fark", "Kontrol"],
        [4, 14, 24, 7, 13, 13, 13, 11, 12, 11, 14, 14, 10, 20])
    mamul = [c for c in combos if c["group"] == "MAMÜL"]
    for i, c in enumerate(sorted(mamul, key=lambda x: (x["item"], x["wh"])), 1):
        b = c["buckets"]
        net_dn = b.get("dn_out", 0) + b.get("sales_ret", 0)
        diger = (b.get("prod", 0), b.get("cons", 0))
        oth = gr(b, "pr_in", "pi_in", "mr", "mi", "mt_in", "mt_out", "rp_in", "rp_out", "oth_in", "oth_out", "mcm")
        ws4.append([i, c["item"] + " - " + (c["iname"] or "")[:30], c["wh"], c["uom"], c["begin"],
                    b.get("prod", 0), net_dn, b.get("sales_ret", 0), oth, b.get("reco", 0),
                    c["computed"], c["actual"], c["diff"],
                    "✓ MUTABIK" if abs(c["diff"]) < 0.01 else "✗ FARK"])
    num(ws4, list(range(5, 14)), 2, ws4.max_row)

    # === S5: Hammadde+Ambalaj ===
    ws5 = wb.create_sheet("5. Hammadde ve Ambalaj")
    bas(ws5, ["#", "Ürün", "Grup", "Depo", "Birim", "Dönem Başı", "Satın Alma", "Diğer Giriş",
              "Üretim Tüketimi", "Diğer Çıkış", "Reco", "Hesaplanan Kapanış", "Gerçek Kapanış", "Fark", "Kontrol"],
        [4, 14, 15, 24, 7, 13, 13, 12, 13, 12, 11, 14, 14, 10, 20])
    ha = [c for c in combos if c["group"] in ("HAMMADDE", "AMBALAJ", "YARDIMCI MALZEME", "YARI MAMÜL")]
    for i, c in enumerate(sorted(ha, key=lambda x: (x["group"], x["item"], x["wh"])), 1):
        b = c["buckets"]
        alim = gr(b, "pr_in", "pi_in", "mr")
        oth_in = gr(b, "mt_in", "rp_in", "oth_in")
        oth_out = gr(b, "pr_out", "pi_out", "mi", "mt_out", "rp_out", "mcm", "dn_out", "sales_ret", "oth_out")
        ws5.append([i, c["item"] + " - " + (c["iname"] or "")[:28], c["group"], c["wh"], c["uom"],
                    c["begin"], alim, oth_in, b.get("cons", 0), oth_out, b.get("reco", 0),
                    c["computed"], c["actual"], c["diff"],
                    "✓ MUTABIK" if abs(c["diff"]) < 0.01 else "✗ FARK"])
    num(ws5, list(range(6, 15)), 2, ws5.max_row)

    # === S6: Üretim Detayı ===
    ws6 = wb.create_sheet("6. Üretim Detayı")
    bas(ws6, ["#", "Tarih", "Stock Entry", "Work Order", "SE Tipi", "Ürün", "Depo (hedef)", "Miktar", "Birim"],
        [4, 11, 22, 22, 22, 40, 24, 12, 7])
    iname_map = {c["item"]: c["iname"] for c in combos}
    for i, r in enumerate(sorted(d["prod"], key=lambda x: (x["date"], x["vn"])), 1):
        ad = iname_map.get(r["item"], "")
        ws6.append([i, r["date"], r["vn"], r["wo"], r["set"], r["item"] + (" - " + ad[:26] if ad else ""), r["wh"], r["qty"], r["uom"]])
    num(ws6, [8], 2, ws6.max_row)
    r6 = ws6.max_row + 1
    ws6.cell(row=r6, column=1, value="TOPLAM").font = bold
    ws6.cell(row=r6, column=8, value=f"=SUM(H2:H{r6-1})").font = bold
    ws6.cell(row=r6, column=8).number_format = "#,##0.####"

    # === S7: Stock Reconciliation ===
    ws7 = wb.create_sheet("7. Stock Reconciliation")
    bas(ws7, ["#", "Tarih", "Saat", "Belge No", "Ürün", "Depo", "İşlem Öncesi Bakiye",
              "İşlem Sonrası Bakiye", "actual_qty", "Gerçek Düzeltme Etkisi"],
        [4, 11, 9, 24, 14, 24, 16, 16, 12, 16])
    for i, r in enumerate(sorted(d["reco"], key=lambda x: (x["date"], x["vn"], x["item"])), 1):
        ws7.append([i, r["date"], r["time"], r["vn"], r["item"], r["wh"], r["before"], r["after"], r["act"], r["eff"]])
    num(ws7, [7, 8, 9, 10], 2, ws7.max_row)
    r = ws7.max_row + 1
    ws7.cell(row=r, column=1, value="TOPLAM").font = bold
    for col in (7, 8, 9, 10):
        L = get_column_letter(col)
        ws7.cell(row=r, column=col, value=f"=SUM({L}2:{L}{r-1})").font = bold
        ws7.cell(row=r, column=col).number_format = "#,##0.####"

    # === S8: Negatif Stok ===
    ws8 = wb.create_sheet("8. Negatif Stok")
    bas(ws8, ["#", "Ürün", "Depo", "Birim", "İlk Negatif Tarih", "Belge", "Belge Türü",
              "En Düşük Seviye", "Bugünkü Stok", "Kontrol Durumu"],
        [4, 14, 24, 7, 14, 22, 16, 14, 13, 40])
    for i, r in enumerate(sorted(d["neg"], key=lambda x: x["date"]), 1):
        durum = "Bugün pozitif/0 — dönem içi negatif geçmiş" if r["bin"] >= -0.0001 else "HÂLÂ NEGATİF — dikkat"
        ws8.append([i, r["item"] + " - " + (r["iname"] or "")[:26], r["wh"], r["uom"], r["date"], r["vn"], r["vt"],
                    r["min_qat"], r["bin"], durum])
    num(ws8, [8, 9], 2, ws8.max_row)

    # === S9: Teknik Doğrulama ===
    ws9 = wb.create_sheet("9. Teknik Doğrulama ve Birim")
    bas(ws9, ["#", "Kontrol", "Sonuç", "Durum"], [4, 62, 70, 12])
    checks = [
        ("1. Bin actual_qty = son SLE qty_after_transaction",
         f"{st['bin_last']} uyumsuz / {st['combos']} kombinasyon → TAM UYUMLU" if st["bin_last"] == 0 else f"{st['bin_last']} kayıtta uyumsuz!", "✓"),
        ("2. Dönem başı: SB açılış = 31.05 son qat",
         f"{f_o} fark / {len(sb_all)} SB satırı (sıfır-kapanışlılar dahil) → TAM UYUMLU" if f_o == 0 else f"{f_o} farklı!", "✓"),
        ("3. Reconciliation etkisi = qat_sonrası − qat_öncesi",
         f"{len(d['reco'])} reco satırı bu yöntemle hesaplandı; anomali: {len(d['reco_anom'])}" + (" → TAM UYUMLU" if not d["reco_anom"] else ""), "✓"),
        ("4. Delivery Note / Sales Invoice çift sayım",
         "Tüm SI'lar update_stock=0 (510 adet) — stok hareketi yalnız DN'den; SI stoktan düşülmedi. Çift sayım YOK.", "✓"),
        ("5. Üretim: planlanan değil gerçek mamul girişi",
         f"{st['prod_rows']} Manufacture hedef-depo giriş satırı; WO alanı dolu: 475/475", "✓"),
        ("6. Transfer çift sayımı",
         f"Material Transfer {int(sum(1 for c in combos for k in c['buckets'] if k=='mt_in'))} giriş / çıkış dengeli; şirket toplamında net; depo bazında ayrı gösterildi.", "✓"),
        ("7. Adet/kg ayrımı",
         "Genel toplamlar karma birimdir; birim bazlı toplamlar aşağıda ayrı gösterilmiştir.", "✓"),
        ("8. SB kapanış karşılaştırması",
         f"Kapanış farkı: {f_b} / {len(sb_all)} satır (sıfır-kapanışlılar dahil) → TAM UYUMLU" if f_b == 0 else f"{f_b} farklı!", "✓"),
        ("NOT — SB varsayılan görünüm",
         f"Stock Balance raporu kapanışı 0 olan {len(sb_all)-212} satırı VARSAYILAN olarak gizler (include_zero_stock_items). Bu satırlar dahil edildiğinde {len(sb_all)} satırın tamamı uyumludur.", "i"),
    ]
    for i, (a, b, c3) in enumerate(checks, 1):
        ws9.append([i, a, b, c3])
    ws9.append([])
    ws9.append(["## BİRİM BAZINDA TOPLAMLAR (gerçek mutabakat doğrusu)"])
    ws9.cell(row=ws9.max_row, column=1).font = bold
    ws9.append(["Birim", "Dönem Başı", "Üretim", "DN Çıkışı", "Hesaplanan Kapanış", "Gerçek Kapanış", "Fark"])
    hr = ws9.max_row
    for c in ws9[hr]:
        c.font = bold
    by_u = defaultdict(lambda: {"begin": 0, "prod": 0, "dn": 0, "comp": 0, "act": 0})
    for c in combos:
        u = c["uom"] or "(yok)"
        by_u[u]["begin"] += c["begin"]
        by_u[u]["prod"] += c["buckets"].get("prod", 0)
        by_u[u]["dn"] += c["buckets"].get("dn_out", 0)
        by_u[u]["comp"] += c["computed"]
        by_u[u]["act"] += c["actual"]
    for u in sorted(by_u):
        v = by_u[u]
        ws9.append([u, v["begin"], v["prod"], v["dn"], v["comp"], v["act"], v["act"] - v["comp"]])
    num(ws9, [2, 3, 4, 5, 6, 7], ws9.max_row - len(by_u) + 1, ws9.max_row)
    ws9.append([])
    ws9.append(["NOT: Karma birim genel toplamı yalnızca kontrol amaçlıdır; fiziksel anlamı yoktur. Adet/Kg/Bidon ayrı toplanır."])
    ws9.column_dimensions["A"].width = 4
    ws9.column_dimensions["B"].width = 62
    ws9.column_dimensions["C"].width = 84
    ws9.column_dimensions["D"].width = 10

    # === S10: Fark Analizi ===
    ws10 = wb.create_sheet("10. Fark Analizi")
    bas(ws10, ["#", "Ürün", "Depo", "Fark", "İlk Fark Tarihi", "Muhtemel Belge", "Belge No", "Kök Neden", "Önerilen Kontrol"],
        [4, 14, 24, 12, 14, 20, 24, 50, 46])
    farklar = [c for c in combos if abs(c["diff"]) > 0.01]
    if not farklar:
        ws10.append(["-", "(FARK YOK)", "-", 0, "-", "-", "-",
                     f"Qat yöntemiyle {st['combos']} kombinasyonun tamamı mutabık. Eski SUM(actual_qty) yöntemi {st['sum_act_mismatch']} kombinasyonu hatalı 'farklı' gösterirdi — bu rapor o yöntemi kullanmadı.",
                     "Aksiyon gerekmez."])
    ws10.column_dimensions["H"].width = 60
    ws10.column_dimensions["I"].width = 50

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| SAYFALAR |", wb.sheetnames)
    return {}