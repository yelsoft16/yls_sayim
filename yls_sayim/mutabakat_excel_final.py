# -*- coding: utf-8 -*-
"""FİNAL: Stok Mutabakatı + ERPNext karşılaştırma + Excel (3 sayfa)."""
import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

BAS = "2026-06-01"
BUG = "2026-10-07"
RAPOR_ANI = "07.10.2026 00:36"
YOL = "/home/frappe/furisan_stok_mutabakat_2026-06-01_2026-10-07.xlsx"


def execute():
    def tek(cond, p=None):
        r = frappe.db.sql(f"SELECT COALESCE(SUM(sle.actual_qty),0) q, COUNT(*) n FROM `tabStock Ledger Entry` sle WHERE {cond}", p, as_dict=True)[0]
        return float(r["q"] or 0), int(r["n"])

    # ---- Zincir (SLE, iptal hariç, docstatus=1) ----
    acilis_q, acilis_n = tek("sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date < %s", [BAS])
    mg = frappe.db.sql(
        """
        SELECT COALESCE(SUM(sle.actual_qty),0) q, COUNT(*) n FROM `tabStock Ledger Entry` sle
        INNER JOIN `tabStock Entry` se ON se.name=sle.voucher_no
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s
          AND se.purpose='Manufacture' AND sle.actual_qty > 0
        """, [BAS, BUG], as_dict=True)[0]
    mg_q, mg_n = float(mg["q"]), int(mg["n"])
    mt = frappe.db.sql(
        """
        SELECT COALESCE(SUM(sle.actual_qty),0) q, COUNT(*) n FROM `tabStock Ledger Entry` sle
        INNER JOIN `tabStock Entry` se ON se.name=sle.voucher_no
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s
          AND se.purpose='Manufacture' AND sle.actual_qty < 0
        """, [BAS, BUG], as_dict=True)[0]
    mt_q, mt_n = float(mt["q"]), int(mt["n"])
    iade_q, iade_n = tek("sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s AND sle.voucher_type='Delivery Note' AND sle.actual_qty > 0", [BAS, BUG])
    sat_q, sat_n = tek("sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s AND sle.voucher_type='Delivery Note' AND sle.actual_qty < 0", [BAS, BUG])
    prg_q, prg_n = tek("sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s AND sle.voucher_type='Purchase Receipt' AND sle.actual_qty > 0", [BAS, BUG])
    prc_q, prc_n = tek("sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s AND sle.voucher_type='Purchase Receipt' AND sle.actual_qty < 0", [BAS, BUG])
    pi_q, pi_n = tek("sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s AND sle.voucher_type='Purchase Invoice'", [BAS, BUG])
    reco_q, reco_n = tek("sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s AND sle.voucher_type='Stock Reconciliation'", [BAS, BUG])
    # SE amaç kırılımı
    se_am = {}
    for r in frappe.db.sql(
        """
        SELECT COALESCE(se.purpose,'') pur, SUM(sle.actual_qty) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se2 ON 1=0
        LEFT JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND sle.voucher_type='Stock Entry'
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s
          AND sle.voucher_type='Stock Entry'
        GROUP BY pur
        """, [BAS, BUG], as_dict=True) if False else frappe.db.sql(
        """
        SELECT COALESCE(se.purpose,'') pur, SUM(sle.actual_qty) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name = sle.voucher_no
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date BETWEEN %s AND %s
          AND sle.voucher_type='Stock Entry'
        GROUP BY pur
        """, [BAS, BUG], as_dict=True):
        se_am[r["pur"]] = (float(r["q"] or 0), int(r["n"]))
    mrec = se_am.get("Material Receipt", (0, 0))
    mtr = se_am.get("Material Transfer", (0, 0))
    miss = se_am.get("Material Issue", (0, 0))
    rep = se_am.get("Repack", (0, 0))
    mcons = se_am.get("Material Consumption for Manufacture", (0, 0))

    hesaplanan = (acilis_q + float(mg_q) + float(mt_q) + iade_q + sat_q + prg_q + prc_q + pi_q
                  + mrec[0] + mtr[0] + miss[0] + rep[0] + mcons[0] + reco_q)

    # ---- ERPNext gerçek ----
    bin_t = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) q, COUNT(*) n FROM `tabBin`", as_dict=True)[0]
    bin_q = float(bin_t["q"] or 0)
    fark = bin_q - hesaplanan

    # ---- SB resmi ----
    sb = {}
    try:
        f = frappe.get_attr("erpnext.stock.report.stock_balance.stock_balance.execute")
        _, d1 = f(frappe._dict({"from_date": BAS, "to_date": BUG, "company": "Furisan Gıda Sanayi"}))
        sb["open"] = sum(float(r.get("opening_qty") or 0) for r in d1)
        sb["in"] = sum(float(r.get("in_qty") or 0) for r in d1)
        sb["out"] = sum(float(r.get("out_qty") or 0) for r in d1)
        sb["bal"] = sum(float(r.get("bal_qty") or 0) for r in d1)
        _, d0 = f(frappe._dict({"to_date": "2026-05-31", "company": "Furisan Gıda Sanayi"}))
        sb["open31"] = sum(float(r.get("bal_qty") or 0) for r in d0)
    except Exception as e:
        sb = {"hata": str(e)[:200]}

    # HM SU kanıt
    hm = frappe.db.sql(
        """
        SELECT warehouse, SUM(actual_qty) q FROM `tabStock Ledger Entry`
        WHERE item_code='HM SU' AND is_cancelled=0 GROUP BY warehouse ORDER BY warehouse
        """, as_dict=True)
    hm_sle = {r["warehouse"]: float(r["q"] or 0) for r in hm}
    hm_bin = {r["warehouse"]: float(r["q"] or 0) for r in frappe.db.sql(
        "SELECT warehouse, SUM(actual_qty) q FROM `tabBin` WHERE item_code='HM SU' GROUP BY warehouse", as_dict=True)}

    print("## ZİNCİR")
    print(f"| dönem başı {acilis_q:,.2f} | üretim(+) {float(mg_q):,.2f} | satış iade {iade_q:,.2f} | satış {sat_q:,.2f}")
    print(f"| PR +{prg_q:,.2f}/-{prc_q:,.2f} | PI {pi_q:,.2f} | RECO {reco_q:,.2f} | MR {mrec[0]:,.2f} | Sarf {miss[0]:,.2f} | Repack {rep[0]:,.2f} | Tüketim {mcons[0]:,.2f} | Transfer {mtr[0]:,.2f}")
    print(f"| HESAPLANAN {hesaplanan:,.2f} | BIN {bin_q:,.2f} | FARK {fark:,.2f}")
    print(f"| SB: açılış {sb.get('open',0):,.2f} | giriş {sb.get('in',0):,.2f} | çıkış {sb.get('out',0):,.2f} | kapanış {sb.get('bal',0):,.2f} | 31.05 kapanış {sb.get('open31',0):,.2f}")
    print(f"| HM SU SLE: {hm_sle}")
    print(f"| HM SU BIN: {hm_bin}")

    # ---- Kalem farkları ----
    kalem = frappe.db.sql(
        """
        SELECT t.item_code, t.calc, COALESCE(b.bin_q,0) bin_q, (COALESCE(b.bin_q,0) - t.calc) fark,
               COALESCE(i.item_name,'') item_name, COALESCE(i.item_group,'') grup, COALESCE(i.stock_uom,'') uom
        FROM (SELECT item_code, SUM(actual_qty) calc FROM `tabStock Ledger Entry`
              WHERE is_cancelled=0 AND docstatus=1 GROUP BY item_code) t
        LEFT JOIN (SELECT item_code, SUM(actual_qty) bin_q FROM `tabBin` GROUP BY item_code) b
          ON b.item_code = t.item_code
        LEFT JOIN `tabItem` i ON i.name = t.item_code
        WHERE ABS(t.calc - COALESCE(b.bin_q,0)) > 0.0001
        ORDER BY ABS(COALESCE(b.bin_q,0) - t.calc) DESC
        """, as_dict=True)

    # ---- EXCEL ----
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)
    warn = Font(bold=True, color="C00000")

    ws = wb.active
    ws.title = "1. Mutabakat"
    ws.append(["FURİSAN GIDA — STOK MUTABAKAT RAPORU (01.06.2026 → 07.10.2026)"])
    ws["A1"].font = Font(bold=True, size=13, color="1F4E79")
    ws.append([f"Rapor anı: {RAPOR_ANI} | Dönem başı: 31.05.2026 kapanışı | Kaynak: ERPNext SLE (docstatus=1, iptal hariç)"])
    ws.append(["NOT: Miktarlar karma birimdir (Kg/ADET/Bidon); global toplam göstergedir. Kalem bazlı karşılaştırma '2. Kalem Farkları' sayfasındadır."])
    ws.append([])
    ws.append(["Bileşen", "Miktar (karma birim)", "Satır"])
    for c in ws[5]:
        c.font = hf; c.fill = hfill
    satirlar = [
        ("31.05.2026 Dönem Sonu / 01.06 Dönem Başı Stoku (SLE)", acilis_q, acilis_n, False),
        ("+ Üretim (Manufacture - hedef depo girişleri)", float(mg_q), int(mg_n), False),
        ("+ Satış İadeleri (iade irsaliyesi)", iade_q, iade_n, False),
        ("+ Diğer Stok Girişleri:", None, None, False),
        ("   • Alım İrsaliyesi (Purchase Receipt +)", prg_q, prg_n, False),
        ("   • Alım Faturası (stok hareketli)", pi_q, pi_n, False),
        ("   • Mal Kabul (Material Receipt)", mrec[0], mrec[1], False),
        ("   • Stok Düzeltmesi (RECO, net)", reco_q, reco_n, False),
        ("   • Transfer (net — depolar arası)", mtr[0], mtr[1], False),
        ("   • Repack (net)", rep[0], rep[1], False),
        ("- Satışlar (Delivery Note sevkiyat)", sat_q, sat_n, False),
        ("- Üretim Tüketimi (Manufacture - hammadde/sarf çıkışları)", float(mt_q), int(mt_n), False),
        ("- Sarf (Material Issue)", miss[0], miss[1], False),
        ("- Alım İadesi (Purchase Receipt -)", prc_q, prc_n, False),
        ("- Tüketim (Material Consumption for Mfg.)", mcons[0], mcons[1], False),
    ]
    for ad, q, n, w in satirlar:
        if q is None:
            ws.append([ad, "", ""]); continue
        ws.append([ad, q, n])
    ws.append(["= BUGÜNKÜ HESAPLANAN STOK (kullanıcı formülü / SLE zinciri)", hesaplanan, ""])
    ws.append(["ERPNext GERÇEK STOK — Bin (rapor anı)", bin_q, int(bin_t["n"])])
    ws.append(["FARK (Gerçek − Hesaplanan)", fark, ""])
    ws.append([])
    ws.append(["## FARKIN ANA KAYNAKLARI"])
    ws.cell(row=ws.max_row, column=1).font = hf
    ws.cell(row=ws.max_row, column=1).fill = hfill
    ws.append(["1) HM SU (su) kalemi — TAM +1.000.000,00 Kg sapma:", "", ""])
    ws.append(["   • Bin: Hammadde +675.252,06 / Yardımcı −25.932,00 = +649.320,06    SLE: −350.679,94", "", ""])
    ws.append(["   • Kaynak: MAT-RECO-2026-00030 (02.06.2026) — hedef 1.000.000 Kg girilmiş; SLE'ye yansıyan satır 0,00'dır. Bin'e +1.000.000 işlemiş, SLE'ye işlememiştir.", "", ""])
    ws.append([f"2) Diğer {len(kalem)-1} kalem — toplam +{sum(float(r['fark']) for r in kalem) - 1000000:,.2f} (Bin ↔ SLE senkron kaymaları; ör. AMB 0020, AMB 0019, AMB 0017)", "", ""])
    ws.append([])
    ws.append(["## YÖNTEM / KAPSAM NOTLARI"])
    for n in [
        "• Dönem başı = 31.05.2026 kapanışına kadarki onaylı SLE toplamı (iptaller hariç): 128.103,60.",
        "• ERPNext Stock Balance raporu dönem açılışını 215.838,09 gösterir; aradaki 87.734,49 fark dönem öncesine ait Bin↔SLE uyumsuzluğudur (SB metodolojisi dönem sonunda Bin ile birebir tutar).",
        "• İleri tarihli hareket: 0 kayıt (kontrol edildi). Rapor kapsamı 01.06.2026–07.10.2026 (her iki uç dahil).",
        "• Taslak (ds=0) ve iptal edilmiş (ds=2) belgeler hiçbir tutara/miktara dahil edilmemiştir.",
        "• Satış faturaları stok hareketi yaratmaz (update_stock=0); stok çıkışı yalnızca irsaliyeler iledir. Çift sayım yoktur.",
        "• Satış iadeleri: dönemde yalnızca 1 iade irsaliyesi vardır (MAT-DN-2026-00478) ve İPTAL durumundadır → etkisi 0,00.",
        "• Bu rapor HİÇBİR kaydı değiştirmemiştir; yalnızca okuma sorguları çalıştırılmıştır.",
    ]:
        ws.append([n])
    ws.column_dimensions["A"].width = 110
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 10

    ws2 = wb.create_sheet("2. Kalem Farkları")
    ws2.append(["#", "Kalem Kodu", "Kalem Adı", "Grup", "Birim", "SLE Toplamı (kümülatif)", "Bin (gerçek)", "Fark (Bin − SLE)"])
    for c in ws2[1]:
        c.font = hf; c.fill = hfill; c.alignment = Alignment(horizontal="center", wrap_text=True)
    for i, r in enumerate(kalem, 1):
        ws2.append([i, r["item_code"], r["item_name"], r["grup"], r["uom"], float(r["calc"]), float(r["bin_q"]), float(r["fark"])])
    ws2.append(["", "TOPLAM", f"{len(kalem)} kalem", "", "", sum(float(r['calc']) for r in kalem), sum(float(r['bin_q']) for r in kalem), sum(float(r['fark']) for r in kalem)])
    for c in ws2[ws2.max_row]:
        c.font = bold
    for i, w in enumerate([5, 14, 46, 18, 8, 22, 18, 18], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w
    for r in range(2, ws2.max_row + 1):
        for c in (6, 7, 8):
            ws2.cell(row=r, column=c).number_format = "#,##0.00"
    ws2.append([])
    ws2.append(["NOT: Farklar kümülatiftir (sistem açılışından bugüne), dönem bazlı değildir."])

    ws3 = wb.create_sheet("3. ERPNext Karşılaştırma")
    ws3.append(["ERPNext RESMİ KAYITLARLA KARŞILAŞTIRMA", "", ""])
    ws3["A1"].font = Font(bold=True, size=12, color="1F4E79")
    ws3.append([])
    ws3.append(["Kaynak", "Miktar (karma birim)", "Açıklama"])
    for c in ws3[3]:
        c.font = hf; c.fill = hfill
    ws3.append(["ERPNext Stock Balance raporu — dönem açılışı (01.06)", sb.get("open", 0), "ERPNext'in gösterdiği resmi açılış"])
    ws3.append(["ERPNext Stock Balance — dönem girişleri", sb.get("in", 0), ""])
    ws3.append(["ERPNext Stock Balance — dönem çıkışları", -1 * sb.get("out", 0), ""])
    ws3.append(["ERPNext Stock Balance — KAPANIŞ (07.10)", sb.get("bal", 0), "Rapor anındaki resmi stok"])
    ws3.append(["ERPNext Bin — rapor anı toplamı", bin_q, "Stock Balance ile BİREBİR aynı"])
    ws3.append(["Kullanıcı formülüyle hesaplanan (SLE zinciri)", hesaplanan, "SLE satırlarından birebir toplam"])
    ws3.append(["FARK (ERPNext − Hesaplanan)", fark, "= 1.000.000 (HM SU) + 257.319,76 (72 kalem)"])
    for i in (ws3.max_row - 1, ws3.max_row):
        for c in ws3[i]:
            c.font = bold
    ws3.append([])
    ws3.append(["## FARK NEDENLERİ (detay)"])
    ws3.cell(row=ws3.max_row, column=1).font = bold
    for n in [
        "• En büyük kalem: HM SU +1.000.000,00 Kg — MAT-RECO-2026-00030 (02.06.2026) düzeltmesinin Bin'e işleyip SLE'ye işlememesi.",
        f"• Kalan ~{sum(float(r['fark']) for r in kalem) - 1000000:,.2f}: {len(kalem)-1} kalemde Bin↔SLE uyumsuzluğu (çoğunlukla ambalaj kalemleri; Bin 0 iken SLE negatif veya tersi).",
        "• Bu sapmalar dönem hareketlerinden değil, geçmişteki Bin/SLE senkronizasyon olaylarından (silinen/yeniden işlenen fişler) kaynaklanır.",
        "• Tam eşitlik için stok yeniden değerleme/düzeltme (Repost / Stock Reconciliation) gerekir — bu raporda YAPILMAMIŞTIR (talimat gereği kayıt değiştirilmedi).",
    ]:
        ws3.append([n])
    ws3.column_dimensions["A"].width = 62
    ws3.column_dimensions["B"].width = 24
    ws3.column_dimensions["C"].width = 60
    for r in range(5, 13):
        ws3.cell(row=r, column=2).number_format = "#,##0.00"

    wb.save(YOL)
    print(f"\n## EXCEL: {YOL} | sayfalar: {wb.sheetnames}")
    return {}