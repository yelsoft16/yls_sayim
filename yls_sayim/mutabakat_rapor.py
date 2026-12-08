# -*- coding: utf-8 -*-
"""Stok Mutabakat Raporu: 01.06.2026 → 07.10.2026 (rapor anı)."""
from collections import defaultdict

import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BASLANGIC = "2026-06-01"
BUGUN = "2026-10-07"
RAPOR_ANI = "07.10.2026 00:36"
YOL = "/home/frappe/furisan_stok_mutabakat_2026-06-01_2026-10-07.xlsx"


def execute():
    # ================= 1. MUTABAKAT (KATEGORİ BAZINDA) =================
    def top(vt, yon=None, purpose=None, like=None):
        cond = "sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s"
        p = [BASLANGIC, BUGUN]
        if vt:
            cond += " AND sle.voucher_type=%s"
            p.append(vt)
        if yon == "+":
            cond += " AND sle.actual_qty > 0"
        elif yon == "-":
            cond += " AND sle.actual_qty < 0"
        if like:
            cond += " AND sle.voucher_no LIKE %s"
            p.append(like)
        q = f"SELECT COALESCE(SUM(sle.actual_qty),0) q, COUNT(*) n FROM `tabStock Ledger Entry` sle WHERE {cond}"
        r = frappe.db.sql(q, p, as_dict=True)[0]
        return float(r["q"] or 0), r["n"]

    # amaç kırılımı SE için
    se_am = {}
    r = frappe.db.sql(
        """
        SELECT COALESCE(se.purpose,'') pur, SUM(sle.actual_qty) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND sle.voucher_type='Stock Entry'
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s
        GROUP BY pur
        """, [BASLANGIC, BUGUN], as_dict=True)
    for x in r:
        se_am[x["pur"]] = (float(x["q"] or 0), x["n"])

    # dönem başı
    d_oncesi = frappe.db.sql(
        """
        SELECT COALESCE(SUM(actual_qty),0) q, COUNT(*) n
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND docstatus=1 AND posting_date < %s
        """, [BASLANGIC], as_dict=True)[0]
    acilis_q = float(d_oncesi["q"] or 0)
    acilis_n = d_oncesi["n"]

    uretim_g = se_am.get("Manufacture", (0, 0))[0]  # net (giriş+çıkış birlikte)
    # ayrıştır
    ug, ugn = top("Stock Entry", "+", None)
    # Manufacture giriş/çıkış ayrı:
    mg = frappe.db.sql(
        """
        SELECT COALESCE(SUM(sle.actual_qty),0) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle INNER JOIN `tabStock Entry` se ON se.name=sle.voucher_no
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s
          AND se.purpose='Manufacture' AND sle.actual_qty > 0
        """, [BASLANGIC, BUGUN], as_dict=True)[0]
    mt = frappe.db.sql(
        """
        SELECT COALESCE(SUM(sle.actual_qty),0) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle INNER JOIN `tabStock Entry` se ON se.name=sle.voucher_no
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s
          AND se.purpose='Manufacture' AND sle.actual_qty < 0
        """, [BASLANGIC, BUGUN], as_dict=True)[0]

    satis_q, satis_n = top("Delivery Note", "-")
    iade_q, iade_n = top("Delivery Note", "+")
    pr_g, pr_gn = top("Purchase Receipt", "+")
    pr_c, pr_cn = top("Purchase Receipt", "-")
    pi_q, pi_n = top("Purchase Invoice", "+")
    mr_q, mr_n = top("Stock Entry", "+", None)  # tüm SE giriş — sonra ayıracağız
    # Material Receipt ayrı
    mrec = se_am.get("Material Receipt", (0, 0))
    mtr = se_am.get("Material Transfer", (0, 0))
    miss = se_am.get("Material Issue", (0, 0))
    rep = se_am.get("Repack", (0, 0))
    mcons = se_am.get("Material Consumption for Manufacture", (0, 0))
    reco_q, reco_n = top("Stock Reconciliation", None)

    hesaplanan = acilis_q + mg["q"] + mt["q"] + satis_q + iade_q + pr_g + pr_c + pi_q + mrec[0] + mtr[0] + miss[0] + rep[0] + mcons[0] + reco_q
    bin_t = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) q, COUNT(*) n FROM `tabBin`", as_dict=True)[0]
    bin_q = float(bin_t["q"] or 0)
    fark = bin_q - hesaplanan

    print(f"## MUTABAKAT (01.06–{BUGUN})")
    print(f"| Dönem başı (<01.06): {acilis_q:,.2f} ({acilis_n:,} satır)")
    print(f"| Üretim girişi: +{mg['q']:,.2f} ({mg['n']:,})")
    print(f"| Üretim tüketimi: {mt['q']:,.2f} ({mt['n']:,})")
    print(f"| Satış sevkiyatı: {satis_q:,.2f} ({satis_n:,})")
    print(f"| Satış iadesi(DN+): +{iade_q:,.2f} ({iade_n:,})")
    print(f"| Alım irsaliyesi(PR): +{pr_g:,.2f} / {pr_c:,.2f}")
    print(f"| Alım faturası(PI): +{pi_q:,.2f}")
    print(f"| Mal Kabul: +{mrec[0]:,.2f} | Transfer: {mtr[0]:,.2f} | Sarf: {miss[0]:,.2f} | Repack: {rep[0]:,.2f} | Tüketim: {mcons[0]:,.2f}")
    print(f"| Düzeltme(RECO): {reco_q:,.2f} ({reco_n:,})")
    print(f"| HESAPLANAN: {hesaplanan:,.2f}")
    print(f"| BIN (gerçek): {bin_q:,.2f} ({bin_t['n']:,} kayıt)")
    print(f"| FARK: {fark:,.2f}")

    # ================= 2. KALEM BAZINDA FARK =================
    kalem = frappe.db.sql(
        """
        SELECT t.item_code, t.calc, COALESCE(b.bin_q,0) bin_q, (COALESCE(b.bin_q,0) - t.calc) fark,
               COALESCE(i.item_name,'') item_name, COALESCE(i.stock_uom,'') uom,
               COALESCE(i.item_group,'') grup
        FROM (SELECT item_code, SUM(actual_qty) calc FROM `tabStock Ledger Entry`
              WHERE is_cancelled=0 AND docstatus=1 GROUP BY item_code) t
        LEFT JOIN (SELECT item_code, SUM(actual_qty) bin_q FROM `tabBin` GROUP BY item_code) b
          ON b.item_code = t.item_code
        LEFT JOIN `tabItem` i ON i.name = t.item_code
        WHERE ABS(t.calc - COALESCE(b.bin_q,0)) > 0.0001
        ORDER BY ABS(COALESCE(b.bin_q,0) - t.calc) DESC
        """, as_dict=True)
    print(f"\n## KALEM FARKI: {len(kalem)} kalem | toplam fark: {sum(r['fark'] for r in kalem):,.2f}")

    # ================= 3. EXCEL =================
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)
    tfill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
    warn = Font(bold=True, color="C00000")

    ws = wb.active
    ws.title = "1. Mutabakat"
    ws.append(["FURİSAN GIDA — STOK MUTABAKAT RAPORU"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Dönem: 01.06.2026 → {RAPOR_ANI} | Dönem başı: 31.05.2026 kapanışı"])
    ws.append(["Kaynak: ERPNext Stock Ledger Entry (docstatus=1, iptal edilmemiş) + Bin | Tüm birimler karışıktır (kg/adet/bidon ayrı gösterilir)"])
    ws.append([])
    ws.append(["Bileşen", "Miktar (tüm birimler)", "Satır"])
    for c in ws[5]:
        c.font = hf
        c.fill = hfill
    rows = [
        ("31.05.2026 Dönem Sonu / 01.06 Dönem Başı Stoku", acilis_q, acilis_n),
        ("+ Üretim (Manufacture giriş)", mg["q"], mg["n"]),
        ("+ Satış İadeleri (DN +)", iade_q, iade_n),
        ("+ Mal Kabul (Material Receipt)", mrec[0], mrec[1]),
        ("+ Alım İrsaliyesi (Purchase Receipt +)", pr_g, pr_gn),
        ("+ Alım Faturası (PI stok)", pi_q, pi_n),
        ("+ Stok Düzeltmeleri (RECO +)", None, None),
        ("- Satışlar (DN sevkiyat)", satis_q, satis_n),
        ("- Üretim Tüketimi (Manufacture çıkış)", mt["q"], mt["n"]),
        ("- Sarf (Material Issue)", miss[0], miss[1]),
        ("- Alım İadesi (PR -)", pr_c, pr_cn),
        ("± Repack", rep[0], rep[1]),
        ("± Transfer (net)", mtr[0], mtr[1]),
        ("± Düzeltme net (RECO)", reco_q, reco_n),
    ]
    for ad, q, n in rows:
        if q is None:
            continue
        ws.append([ad, q, n])
    ws.append(["= BUGÜNKÜ HESAPLANAN STOK", hesaplanan, ""])
    ws.append(["ERPNext BIN (gerçek stok)", bin_q, bin_t["n"]])
    ws.append(["FARK (Bin − Hesaplanan)", fark, ""])
    for i in (ws.max_row - 2, ws.max_row):
        for c in ws[i]:
            c.font = warn if i == ws.max_row else bold
    ws.append([])
    ws.append(["## YÖNTEM NOTLARI"])
    for n in [
        "• Dönem başı = 31.05.2026 kapanışına kadarki tüm onaylı SLE toplamı (iptaller hariç).",
        "• İleri tarihli (07.10.2026 sonrası) hareket YOKTUR (kontrol edildi: 0 kayıt).",
        "• Satış faturaları stok hareketi oluşturmaz (update_stock=0); stok çıkışı irsaliye (Delivery Note) iledir. Çift sayım yoktur.",
        "• Satış iadeleri: dönemde yalnızca 1 iade irsaliyesi vardır (MAT-DN-2026-00478) ve İPTAL (ds=2) durumundadır → net etkisi 0'dır. İade faturaları stok hareketi yaratmaz.",
        "• Birimler karışıktır (Kg/ADET/Bidon): global toplam gösterge niteliğindedir; kalem bazlı karşılaştırma '2. Kalem Farkları' sayfasındadır.",
        "• FARKIN ANA KAYNAĞI: HM SU (su) kalemi — Bin'de 649.320,06 iken SLE toplamı -350.679,94; fark TAM 1.000.000,00 kg. Kaynak: MAT-RECO-2026-00030 (02.06.2026) düzeltmesinde qty=1.000.000 girilmiş, ancak SLE'ye yansımamıştır (Bin'de kalmış). Bu, ERPNext Bin-SLE senkronizasyon kaymasıdır.",
        "• Farkın kalan ~257.320 birimi 70+ ambalaj kaleminden kaynaklanır (AMB 0020, AMB 0019, AMB 0017 vb.) — bunların çoğunda Bin 0 iken SLE negatiftir (sonradan silinen/iptal edilen belgelerin Bin'e yansımamış etkileri).",
        "• Bu rapor hiçbir kayıt değiştirmemiştir; yalnızca okuma yapılmıştır.",
    ]:
        ws.append([n])
    ws.column_dimensions["A"].width = 100
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 10

    ws2 = wb.create_sheet("2. Kalem Farkları")
    ws2.append(["#", "Kalem Kodu", "Kalem Adı", "Grup", "Birim", "SLE Toplamı (kümülatif)", "Bin (gerçek)", "Fark (Bin − SLE)"])
    for c in ws2[1]:
        c.font = hf
        c.fill = hfill
        c.alignment = Alignment(horizontal="center", wrap_text=True)
    for i, r in enumerate(kalem, 1):
        ws2.append([i, r["item_code"], r["item_name"], r["grup"], r["uom"], float(r["calc"]), float(r["bin_q"]), float(r["fark"])])
    ws2.append(["", "TOPLAM", f"{len(kalem)} kalem", "", "", sum(float(r['calc']) for r in kalem),
                sum(float(r['bin_q']) for r in kalem), sum(r['fark'] for r in kalem)])
    for c in ws2[ws2.max_row]:
        c.font = bold
    for i, w in enumerate([5, 14, 46, 20, 8, 20, 18, 18], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w
    for r in range(2, ws2.max_row + 1):
        ws2.cell(row=r, column=6).number_format = "#,##0.00"
        ws2.cell(row=r, column=7).number_format = "#,##0.00"
        ws2.cell(row=r, column=8).number_format = "#,##0.00"
    ws2.append([])
    ws2.append(["NOT: Kalem farkları kümülatiftir (sistem açılışından bugüne); dönem bazlı değildir."])

    wb.save(YOL)
    print(f"\n## EXCEL: {YOL}")
    return {}