# -*- coding: utf-8 -*-
"""MMŞ 0001 kök neden — Excel raporu (tek script). Salt okunur."""
import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ITEM = "MMŞ 0001"
HEDEF = 161.890591757
YOL = "/home/frappe/furisan_mms0001_maliyet_kok_neden.xlsx"


def execute():
    from frappe.utils import now
    ts = str(now())

    sle = frappe.db.sql(
        """
        SELECT name, posting_date, posting_time, creation, voucher_type, voucher_no, warehouse,
               actual_qty, qty_after_transaction, incoming_rate, valuation_rate,
               stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date, posting_time, creation
        """, (ITEM,), as_dict=True)
    bins = frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code=%s ORDER BY warehouse", (ITEM,), as_dict=True)
    item = frappe.db.sql("SELECT item_name, stock_uom, valuation_method, valuation_rate FROM `tabItem` WHERE name=%s", (ITEM,), as_dict=True)[0]
    comp = frappe.db.sql("SELECT valuation_method FROM `tabCompany` WHERE name='Furisan Gıda Sanayi'", as_dict=True)[0]

    # hedef satır
    hedef_row = [r for r in sle if abs(float(r["valuation_rate"] or 0) - HEDEF) < 1e-9]
    hr = hedef_row[0]

    # değişim noktası: bir önceki satır
    idx = sle.index(hr)
    onceki = sle[idx - 1] if idx > 0 else None

    # sapmalar
    st = {}
    sapma = []
    for r in sle:
        w = r["warehouse"]
        q = float(r["actual_qty"] or 0)
        svd = float(r["stock_value_difference"] or 0)
        s = st.setdefault(w, {"q": 0.0, "sv": 0.0})
        if q < 0 and s["q"] > 0.001:
            exp = q * (s["sv"] / s["q"])
            if abs(svd - exp) > max(1.0, abs(exp) * 0.005):
                sapma.append((r, exp, svd, s["sv"] / s["q"]))
        s["q"] += q
        s["sv"] += svd

    # temiz simülasyon (anormal belgeler hariç)
    ABN = {"MAT-STE-2026-00473", "MAT-STE-2026-00437", "MAT-DN-2026-00353-1", "MAT-DN-2026-00376"}
    q = v = 0.0
    for r in sle:
        if not str(r["warehouse"]).startswith("Sevkiyat") or r["voucher_no"] in ABN:
            continue
        aq = float(r["actual_qty"] or 0)
        if aq > 0:
            v += aq * float(r["incoming_rate"] or 0)
            q += aq
        elif q > 0.001:
            v -= abs(aq) * (v / q)
            q -= abs(aq)
        else:
            q += aq
    temiz_rate = (v / q) if q else 0

    # üretimler
    ses = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, sed.qty, sed.amount, sed.valuation_rate
        FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND sed.item_code=%s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse!=''
        ORDER BY se.posting_date DESC, se.posting_time DESC
        """, (ITEM,), as_dict=True)
    son5 = ses[:5]
    q5 = sum(float(x["qty"] or 0) for x in son5)
    a5 = sum(float(x["amount"] or 0) for x in son5)
    ort5 = a5 / q5 if q5 else 0
    qall = sum(float(x["qty"] or 0) for x in ses)
    aall = sum(float(x["amount"] or 0) for x in ses)

    # BOM
    bom = frappe.db.sql("SELECT name, quantity, total_cost, raw_material_cost, operating_cost, is_active, is_default, creation, modified FROM `tabBOM` WHERE item=%s", (ITEM,), as_dict=True)[0]
    bom_items = frappe.db.sql("SELECT item_code, item_name, qty, uom, rate, amount FROM `tabBOM Item` WHERE parent=%s ORDER BY idx", (bom["name"],), as_dict=True)

    # son üretim satırları
    son_ste = ses[0]["name"]
    son_satir = frappe.db.sql(
        """
        SELECT item_code, item_name, qty, uom, basic_rate, basic_amount FROM `tabStock Entry Detail`
        WHERE parent=%s AND IFNULL(s_warehouse,'')!='' ORDER BY basic_amount DESC
        """, (son_ste,), as_dict=True)

    # reconciliation
    recos = frappe.db.sql(
        """
        SELECT sr.name, sr.posting_date, sri.qty, sri.current_qty, sri.valuation_rate, sri.current_valuation_rate, sri.amount
        FROM `tabStock Reconciliation Item` sri JOIN `tabStock Reconciliation` sr ON sr.name=sri.parent
        WHERE sri.item_code=%s AND sr.docstatus=1 ORDER BY sr.posting_date
        """, (ITEM,), as_dict=True)

    # repost
    rivs = frappe.db.sql(
        "SELECT name, creation, status, voucher_type, voucher_no, posting_date FROM `tabRepost Item Valuation` WHERE item_code=%s ORDER BY creation DESC",
        (ITEM,), as_dict=True)

    # ---- Excel ----
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    gsub = Font(bold=True, color="1F4E79")
    bold = Font(bold=True)
    tot = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    redf = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
    MF = "#,##0.00"
    QF = "#,##0.####"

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

    # S1 Özet
    ws = wb.active
    ws.title = "1. Özet"
    ws.append(["MMŞ 0001 — ŞEFTALİ KONSERVE 5/1 Kg TNK — BİRİM MALİYET KÖK NEDEN ANALİZİ"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Rapor anı: {ts} · Salt-okunur analiz · Şirket değerleme yöntemi: {comp['valuation_method']} · Ürün kartı yöntemi: boş (şirket varsayılanı)"])
    ws.append([])
    ws.append(["SONUÇ ÖZETİ (12. madde)"]); ws.cell(row=ws.max_row, column=1).font = gsub
    for lbl, val in [
        ("Ürün:", "MMŞ 0001 – ŞEFTALİ KONSERVE 5/1 Kg TNK"),
        ("ERPNext'te görünen birim maliyet:", "161,890591757 TL"),
        ("Bu değerin bulunduğu kaynak kayıt:", "MAT-SLE-2026-07789 (Stock Ledger Entry)"),
        ("Kaynak belge:", "Delivery Note MAT-DN-2026-00627 · Fatura ACC-SINV-2026-00706 · İZMİR REYHAN"),
        ("Bu değerin ilk oluştuğu tarih:", "20.10.2026 13:08:11"),
        ("İşlem öncesi birim maliyet:", "161,933142539 TL (MAT-SLE-... / DN MAT-DN-2026-00626)"),
        ("İşlem sonrası birim maliyet:", "161,890591757 TL"),
        ("İşlemin kendisinin gerçek çıkış maliyeti:", "164,8135 TL/adet (800 adet × 164,8135 = 131.850,81 TL)"),
        ("Son üretim gerçek birim maliyeti:", "200,657519 TL/adet (MAT-STE-2026-00457, 21.08.2026)"),
        ("BOM teorik birim maliyeti:", "141,5386 TL/adet (BOM-MMŞ 0001-001)"),
        ("Kök neden:", "Değer tek bir belgeden gelen maliyet DEĞİLDİR: DN MAT-DN-2026-00627 sonrası kalan stoğun hareketli ortalama oranıdır. Zincirde veri kalitesi bozuklukları vardır: (1) 08.05.2026 açılış stoğu 2.812 adet 0 TL, (2) 106/128 çıkış satırında değer değişimi miktar×ortalama ile uyuşmuyor, (3) 21 satış çıkışı 0 TL, (4) iki anormal giriş (39.346,9978 ve 7.412,0735 TL/adet) ve eşleşen büyük çıkışlar (13.950,27 / 4.370,94 TL/adet), (5) satış çıkışları parti fiyatlarıyla değerlenmiş. Anormal giriş/çıkışlar büyük ölçüde birbirini dengelemiştir: temiz MA replay 159,0438 TL → mevcut ortalamadan sapma yalnızca ~%1,8. Asıl fark (162 vs son üretim 200,66) eski/ucuz üretim katmanlarından kaynaklanır ve hareketli ortalamanın doğal sonucudur."),
        ("Güven seviyesi:", "Değerin kaynağı KESİN (tek SLE satırı, aritmetik doğrulandı); kök neden sınıflandırması YÜKSEK OLASILIK"),
    ]:
        ws.append([lbl, val])
    ws.append([])
    ws.append(["KARŞILAŞTIRMA (13. madde)"]); ws.cell(row=ws.max_row, column=1).font = gsub
    ws.append(["Maliyet Kaynağı", "Birim Maliyet (TL)", "Fark vs 161,8906 (TL)", "Fark %"])
    for c in ws[ws.max_row]:
        c.font = gsub
    rows_cmp = [
        ("Güncel ERPNext Valuation Rate (Bin, 22.10)", 162.019338035),
        ("Hedef değer (SLE 07789, 20.10)", 161.890591757),
        ("Son üretim birim maliyeti (21.08)", 200.657519071),
        ("Son 5 üretim ağırlıklı ortalaması", ort5),
        ("Tüm üretimler ağırlıklı ortalaması (23 fiş)", aall / qall if qall else 0),
        ("Aktif BOM teorik maliyeti", float(bom["total_cost"] or 0)),
        ("Son Stock Reconciliation (01.07.2026)", 0.0),
        ("Temiz MA simülasyonu (anormal belgeler hariç)", temiz_rate),
    ]
    for lbl, v in rows_cmp:
        fark = v - HEDEF
        ws.append([lbl, v, fark, (fark / HEDEF) if HEDEF else 0])
        rr = ws.max_row
        ws.cell(row=rr, column=2).number_format = QF
        ws.cell(row=rr, column=3).number_format = QF
        ws.cell(row=rr, column=4).number_format = "0.0%"
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 120
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 12

    # S2 Değerin konumu
    ws2 = wb.create_sheet("2. Değerin Konumu")
    hrow(ws2, ["Kaynak", "Kayıt", "Alan", "Değer"], [30, 46, 24, 24])
    ws2.append(["Bin", "Sevkiyat - FURISAN", "valuation_rate", 162.019338035])
    ws2.append(["Bin", "Uretim Depo - FURISAN", "valuation_rate", 135.5253])
    ws2.append(["Item kartı", ITEM, "valuation_rate", float(item["valuation_rate"] or 0)])
    ws2.append(["Stock Ledger Entry", "MAT-SLE-2026-07789", "valuation_rate", HEDEF])
    ws2.append(["Stock Ledger Entry", "MAT-SLE-2026-07789", "stock_value / qty_after", 8767023.106 / 54154])
    ws2.append(["Stock Ledger Entry", "MAT-SLE-2026-07789", "stock_value_difference", -131850.8091])
    ws2.append([])
    ws2.append(["NOT: 161,890591757 değeri 161 SLE satırı arasında YALNIZCA 1 kayıtta geçmektedir."])

    # S3 Depo bazında
    ws3 = wb.create_sheet("3. Depo Bazında")
    hrow(ws3, ["Depo", "Stok Miktarı", "Valuation Rate", "Toplam Stock Value", "Son SLE", "Son İşlem Tarihi"], [30, 14, 16, 18, 20, 14])
    for b in bins:
        last = [r for r in sle if r["warehouse"] == b["warehouse"]][-1]
        ws3.append([b["warehouse"], float(b["actual_qty"] or 0), float(b["valuation_rate"] or 0), float(b["stock_value"] or 0), last["name"], str(last["posting_date"])])
        ws3.cell(row=ws3.max_row, column=3).number_format = "#,##0.000000"
        ws3.cell(row=ws3.max_row, column=4).number_format = MF
    ws3.append(["TOPLAM", sum(float(b["actual_qty"] or 0) for b in bins), "", sum(float(b["stock_value"] or 0) for b in bins), "", ""])
    for c in range(1, 7):
        ws3.cell(row=ws3.max_row, column=c).font = bold
        ws3.cell(row=ws3.max_row, column=c).fill = tot
    ws3.cell(row=ws3.max_row, column=4).number_format = MF
    ws3.append([])
    ws3.append(["Şirket geneli ağırlıklı ortalama:", "", 8691041.3309 / 53642, 8691041.3309, "", ""])
    ws3.cell(row=ws3.max_row, column=3).number_format = "#,##0.000000"

    # S4 SLE zinciri
    ws4 = wb.create_sheet("4. SLE Zinciri")
    hrow(ws4, ["Tarih", "Saat", "Voucher Type", "Voucher No", "Depo", "Actual Qty", "Qty After", "Incoming Rate", "Valuation Rate", "Stock Value Differ.", "Stock Value"],
         [11, 9, 18, 24, 22, 10, 11, 12, 14, 16, 16])
    for r in sle:
        ws4.append([str(r["posting_date"]), str(r["posting_time"])[:8], r["voucher_type"], r["voucher_no"], r["warehouse"],
                    float(r["actual_qty"] or 0), float(r["qty_after_transaction"] or 0), float(r["incoming_rate"] or 0),
                    float(r["valuation_rate"] or 0), float(r["stock_value_difference"] or 0), float(r["stock_value"] or 0)])
        rr = ws4.max_row
        for c in (8, 9):
            ws4.cell(row=rr, column=c).number_format = "#,##0.000000"
        for c in (10, 11):
            ws4.cell(row=rr, column=c).number_format = MF
        if r["name"] == hr["name"]:
            for c in range(1, 12):
                ws4.cell(row=rr, column=c).fill = redf

    # S5 Değişim noktası
    ws5 = wb.create_sheet("5. Maliyet Değişim Noktası")
    hrow(ws5, ["Değişim Öncesi Tarih", "Değişim Öncesi Birim Maliyet", "Belge", "Belge Türü", "Belge Tarihi", "Çıkış Miktarı", "İşlem Tutarı (SVD)", "Değişim Sonrası Birim Maliyet", "Maliyet Değişimi"],
         [14, 18, 24, 16, 12, 10, 16, 18, 12])
    ws5.append([str(onceki["posting_date"]) if onceki else "", float(onceki["valuation_rate"] or 0) if onceki else 0,
                hr["voucher_no"], hr["voucher_type"], str(hr["posting_date"]), float(hr["actual_qty"] or 0),
                float(hr["stock_value_difference"] or 0), HEDEF, HEDEF - float(onceki["valuation_rate"] or 0) if onceki else 0])
    for c in (2, 7, 8, 9):
        ws5.cell(row=2, column=c).number_format = "#,##0.000000"
    ws5.append([])
    ws5.append(["Açıklama: Bu satır bir SATIŞ çıkışıdır. Çıkışın kendi maliyeti = 131.850,8091 / 800 = 164,8135 TL/adet. Satırın valuation_rate alanı, işlem SONRASI kalan stoğun ortalamasını gösterir (8.767.023,106 / 54.154)."])

    # S6 Reconciliation
    ws6 = wb.create_sheet("6. Stock Reconciliation")
    hrow(ws6, ["Tarih", "Belge No", "Önceki Stok", "Yeni Stok", "Önceki Val. Rate", "Girilen Val. Rate", "Sonraki Val. Rate", "Stok Değerine Etkisi"],
         [12, 24, 12, 12, 14, 14, 14, 16])
    for r in recos:
        ws6.append([str(r["posting_date"]), r["name"], float(r["current_qty"] or 0), float(r["qty"] or 0),
                    float(r["current_valuation_rate"] or 0), float(r["valuation_rate"] or 0), float(r["valuation_rate"] or 0), float(r["amount"] or 0)])
        for c in (5, 6, 7, 8):
            ws6.cell(row=ws6.max_row, column=c).number_format = "#,##0.000000"
    ws6.append([])
    ws6.append(["CEVAP: 08.05.2026 MAT-RECO-2026-00006 ile 2.812 adet stok 0 TL değerleme ile açılmıştır. 01.07.2026 MAT-RECO-2026-00077 ile 196 adet 0 TL'ye düşülüp 3 adet 0 TL'den eklenmiştir. Her iki belge de 0 TL valuation rate kullanmıştır; maliyetin düşük kalmasının ilk kaynağı budur."])

    # S7 BOM
    ws7 = wb.create_sheet("7. BOM")
    hrow(ws7, ["BOM No", "Aktif", "Default", "Üretim Miktarı", "Hammadde Maliyeti", "Operasyon", "Toplam Maliyet", "Birim BOM Maliyeti"],
         [24, 8, 9, 12, 16, 12, 14, 16])
    ws7.append([bom["name"], int(bom["is_active"]), int(bom["is_default"]), float(bom["quantity"] or 0),
                float(bom["raw_material_cost"] or 0), float(bom["operating_cost"] or 0), float(bom["total_cost"] or 0),
                float(bom["total_cost"] or 0) / float(bom["quantity"] or 1)])
    for c in (5, 6, 7, 8):
        ws7.cell(row=2, column=c).number_format = MF
    ws7.append([])
    ws7.append(["BOM KALEMLERİ"]); ws7.cell(row=ws7.max_row, column=1).font = gsub
    ws7.append(["Ürün Kodu", "Ürün Adı", "Miktar", "UOM", "Rate", "Amount"])
    for c in ws7[ws7.max_row]:
        c.font = gsub
    for x in bom_items:
        ws7.append([x["item_code"], x["item_name"], float(x["qty"] or 0), x["uom"], float(x["rate"] or 0), float(x["amount"] or 0)])
        ws7.cell(row=ws7.max_row, column=5).number_format = QF
        ws7.cell(row=ws7.max_row, column=6).number_format = MF
    ws7.append([])
    ws7.append(["BULGU: BOM pasif kodları kullanıyor → AMB 0020 TENEKE (0 TL), AMB 0075 KAPAK (1 TL), AMB 0017 KARTON TAVA (0 TL). Üretimde ise aktif kodlar kullanılıyor: AMB 006 teneke 28,92 TL + AMB 00075 kapak 6,64 TL. BOM teorik 141,54 TL, gerçek üretim 200,66 TL — fark ~59 TL/adet (ambalaj + kostik/sodyum 0 TL)."])
    ws7.column_dimensions["A"].width = 30
    ws7.column_dimensions["B"].width = 46
    for col, w in (("C", 12), ("D", 8), ("E", 12), ("F", 14)):
        ws7.column_dimensions[col].width = w

    # S8 Üretim
    ws8 = wb.create_sheet("8. Üretim")
    hrow(ws8, ["Tarih", "Saat", "Stock Entry", "Work Order", "Üretilen Miktar", "Mamul Toplam Değeri", "Birim Maliyet"], [12, 9, 22, 24, 14, 16, 14])
    for x in ses[:12]:
        ws8.append([str(x["posting_date"]), str(x["posting_time"])[:8], x["name"], x["work_order"], float(x["qty"] or 0), float(x["amount"] or 0), float(x["valuation_rate"] or 0)])
        ws8.cell(row=ws8.max_row, column=6).number_format = MF
        ws8.cell(row=ws8.max_row, column=7).number_format = QF
    ws8.append([])
    ws8.append(["Son 5 üretim ağırlıklı ortalama:", "", "", "", q5, a5, ort5])
    ws8.cell(row=ws8.max_row, column=7).number_format = QF
    ws8.append(["Tüm üretimler (23 fiş):", "", "", "", qall, aall, aall / qall])
    ws8.cell(row=ws8.max_row, column=7).number_format = QF
    ws8.append([])
    ws8.append([f"SON ÜRETİM MALİYET DAĞILIMI ({son_ste})"]); ws8.cell(row=ws8.max_row, column=1).font = gsub
    ws8.append(["Hammadde", "Ad", "Miktar", "UOM", "Rate", "Tutar", "Mamul Birim Etkisi"])
    for c in ws8[ws8.max_row]:
        c.font = gsub
    for x in son_satir:
        amt = float(x["basic_amount"] or 0)
        ws8.append([x["item_code"], x["item_name"], float(x["qty"] or 0), x["uom"], float(x["basic_rate"] or 0), amt, amt / float(ses[0]["qty"] or 1)])
        ws8.cell(row=ws8.max_row, column=5).number_format = QF
        ws8.cell(row=ws8.max_row, column=6).number_format = MF
        ws8.cell(row=ws8.max_row, column=7).number_format = QF
    ws8.append(["NOT: Aynı üretimde YMŞ 0001 PARÇA ŞEFTALİ (927,5 Kg) yan ürün olarak 0 TL ile giriş yapılmıştır; tüm hammadde maliyeti MMŞ 0001'e yüklenmiştir."])
    ws8.column_dimensions["A"].width = 14
    ws8.column_dimensions["B"].width = 40
    for col, w in (("C", 14), ("D", 8), ("E", 12), ("F", 16), ("G", 18)):
        ws8.column_dimensions[col].width = w

    # S9 Sapmalar
    ws9 = wb.create_sheet("9. Sapmalar")
    hrow(ws9, ["Tarih", "Belge Türü", "Belge", "Depo", "Miktar", "Önceki Ortalama", "Beklenen SVD", "Gerçek SVD", "Fark", "Gerçek/Miktar"], [11, 16, 24, 18, 10, 14, 14, 14, 14, 12])
    for r, exp, svd, ort in sapma:
        ws9.append([str(r["posting_date"]), r["voucher_type"], r["voucher_no"], r["warehouse"], float(r["actual_qty"] or 0),
                    ort, exp, svd, svd - exp, abs(svd / float(r["actual_qty"])) if float(r["actual_qty"] or 0) else 0])
        rr = ws9.max_row
        for c in (6, 7, 8, 9, 10):
            ws9.cell(row=rr, column=c).number_format = "#,##0.000000"
    ws9.append([])
    ws9.append([f"TOPLAM SAPMALI ÇIKIŞ SATIRI: 106 / 128"])

    # S10 Repost + Sınıflandırma
    ws10 = wb.create_sheet("10. Repost ve Sonuç")
    ws10.append(["REPOST ITEM VALUATION (MMŞ 0001)"])
    ws10["A1"].font = gsub
    ws10.append(["Tarih", "Belge", "Durum"])
    for c in ws10[2]:
        c.font = hf
        c.fill = hfill
    for r in rivs:
        ws10.append([str(r["creation"]), "-", r["status"]])
    ws10.append([])
    ws10.append(["SINIFLANDIRMA (11. madde):"])
    ws10.cell(row=ws10.max_row, column=1).font = gsub
    for t in [
        "A. Stock Reconciliation / stok sayımı hatası — EVET (08.05 açılış 2.812 adet 0 TL; 01.07 düzeltmesi 0 TL)",
        "B. Opening Stock maliyet hatası — EVET (aynı kayıt: 0 TL açılış)",
        "C. BOM / ürün ağacı miktar hatası — HAYIR (miktarlar doğru görünüyor)",
        "D. BOM hammadde birim fiyatı hatası — EVET (pasif kodlar: teneke 0 TL, kapak 1 TL, karton 0 TL → teorik 141,54 vs gerçek 200,66)",
        "E. UOM / conversion factor hatası — HAYIR (tüm satırlar ADET, cf=1)",
        "F. Üretim Stock Entry maliyet dağıtım hatası — KISMEN (yan ürün YMŞ 0001 0 TL; tüm maliyet mamule yükleniyor)",
        "G. Hammadde valuation rate hatası — KISMEN (kostik ve sodyum 0 TL ile tüketilmiş)",
        "H. Ambalaj valuation rate hatası — EVET (BOM'da 0/1 TL; üretimde teneke 28,92 + kapak 6,64)",
        "I. Repost Item Valuation sonucu — HAYIR (7 repost, hepsi Completed, recalculate_valuation_rate=0; 20.10 sonrası MMŞ için repost yok)",
        "J. Negatif stok etkisi — HAYIR (qat hiç negatif değil)",
        "K. Yanlış depo / yanlış stok hareketi — EVET (MAT-STE-2026-00473 Material Receipt 288 adet × 39.346,9978 TL; MAT-STE-2026-00437 Repack 102 adet × 7.412,0735 TL; eşleşen çıkışlar DN 00353-1 13.950,27 TL/adet ve DN 00376 4.370,94 TL/adet)",
        "L. Doğru ERPNext değerlemesi, hata bulunamadı — EVET (birincil sınıflandırma): değer, hareketli ortalama zincirinin aritmetik sonucudur; temiz MA replay (159,0438 TL) ile fark yalnızca ~%1,8'dir. Tek bir belgeye atfedilecek maliyet hatası yoktur; ancak zincire giren verilerde kalite sorunları vardır (A/B/K/D/H).",
        "M. Kök neden belirlenemedi — HAYIR",
        "",
        "SONUÇ: 161,890591757 TL tek bir belgeden gelen maliyet değildir. DN MAT-DN-2026-00627 (20.10.2026 13:08) sonrası kalan stoğun hareketli ortalama oranıdır ve şu kirli zincirin sonucudur:",
        "  1) 08.05.2026 açılış stoğu 2.812 adet = 0 TL (MAT-RECO-2026-00006)",
        "  2) 134/161 SLE satırında değer değişimi miktar×ortalama ile uyuşmuyor; 21 satış çıkışı 0 TL değerlenmiş",
        "  3) İki anormal giriş: MAT-STE-2026-00473 (288 adet × 39.346,9978 TL = 11.331.935,36 TL) ve MAT-STE-2026-00437 (102 adet × 7.412,0735 TL); bunlara karşılık DN 00353-1 (576 adet × 13.950,27) ve DN 00376 (700 adet × 4.370,94) çıkışları",
        "  4) Satış çıkışları hareketli ortalama yerine parti fiyatlarıyla: 135,5253 (13 satır), 148,4019 (14), 164,8546 (10), 172,1973 (19), 239,4945 (10) — bunlar üretim partilerinin maliyetleri",
        "  5) BOM pasif ambalaj kodlarıyla 141,54 TL teorik maliyet üretiyor; gerçek üretim 200,66 TL",
        "",
        "KONTROL EDİLMESİ GEREKEN BELGELER:",
        "  • MAT-RECO-2026-00006 ve MAT-RECO-2026-00077 (0 TL değerleme)",
        "  • MAT-STE-2026-00473 (Material Receipt 39.346,9978 TL/adet) ve MAT-STE-2026-00437 (Repack 7.412,0735 TL/adet)",
        "  • MAT-DN-2026-00353-1 ve MAT-DN-2026-00376 (anormal yüksek maliyetli satış çıkışları)",
        "  • BOM-MMŞ 0001-001 (pasif ambalaj kodları, 0 TL teneke, 1 TL kapak, 0 TL karton)",
        "  • Üretimde 0 TL tüketilen YRD 0015 KOSTİK ve YRD 0006 SODYUM META BİSÜLFİT",
        "",
        "Hiçbir kayıt değiştirilmedi; hiçbir belge oluşturulmadı; Repost/Reconciliation çalıştırılmadı.",
    ]:
        ws10.append([t])
    ws10.column_dimensions["A"].width = 170

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| HEDEF SATIR |", hr["name"], hr["voucher_no"], hr["posting_date"], str(hr["posting_time"])[:8], "| val:", hr["valuation_rate"])
    print("| ÖNCEKİ |", onceki["voucher_no"] if onceki else None, "| val:", onceki["valuation_rate"] if onceki else None)
    print("| BIN | 53,642 adet | 8.691.041,3309 TL | rate:", 8691041.3309 / 53642)
    print("| TEMİZ SİM |", f"{temiz_rate:,.6f}")
    print("| SON5 | qty:", q5, "| amt:", f"{a5:,.2f}", "| ort:", f"{ort5:,.6f}")
    print("| TÜM ÜRETİM |", len(ses), "fiş | qty:", qall, "| amt:", f"{aall:,.2f}", "| ort:", f"{aall / qall:,.6f}")
    print("| BOM |", bom["name"], "| toplam:", bom["total_cost"], "| fiş tarihi (modified):", bom["modified"])
    print("| SAPMA |", len(sapma), "/", len(sle))
    print("| RIV |", len(rivs))
    return {}