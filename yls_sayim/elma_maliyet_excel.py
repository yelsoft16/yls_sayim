# -*- coding: utf-8 -*-
"""MME 0007 — 5/1 teneke elma dolgu birim maliyet raporu (Excel). Salt okunur."""
import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

IT = "MME 0007"
HDR = PatternFill("solid", fgColor="1F4E78")
SUB = PatternFill("solid", fgColor="DDEBF7")
BOLD = Font(bold=True)
WHITE = Font(bold=True, color="FFFFFF")


def _s(ws, r, vals, fill=None, bold=False, fmt=None):
    for i, v in enumerate(vals, 1):
        c = ws.cell(row=r, column=i, value=v)
        if fill:
            c.fill = fill
        if bold:
            c.font = BOLD
        c.alignment = Alignment(vertical="top", wrap_text=True)
        if fmt and i > 1:
            c.number_format = fmt
    return r + 1


def execute():
    item = frappe.db.get_value("Item", IT, ["item_name", "item_group", "stock_uom", "disabled"], as_dict=True)

    bins = frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM tabBin WHERE item_code=%s AND actual_qty<>0", IT, as_dict=True)
    tq = sum(float(b["actual_qty"]) for b in bins)
    tv = sum(float(b["stock_value"]) for b in bins)
    vr = (tv / tq) if tq else 0.0

    bom = frappe.get_doc("BOM", "BOM-MME 0007-001")
    comps = []
    for x in bom.items:
        vr_c = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) q, IFNULL(SUM(stock_value),0) v FROM tabBin WHERE item_code=%s", x.item_code, as_dict=True)[0]
        pi = frappe.db.sql("""SELECT p.name, p.posting_date, i.rate FROM `tabPurchase Invoice` p
                              JOIN `tabPurchase Invoice Item` i ON i.parent=p.name
                              WHERE p.docstatus=1 AND i.item_code=%s ORDER BY p.posting_date DESC LIMIT 1""", x.item_code, as_dict=True)
        comps.append({
            "code": x.item_code, "name": x.item_name, "qty": float(x.qty), "uom": x.uom,
            "rate": float(x.rate or 0), "amount": float(x.amount or 0),
            "cur_vr": (float(vr_c["v"]) / float(vr_c["q"])) if float(vr_c["q"]) else 0.0,
            "pi_rate": float(pi[0]["rate"]) if pi else None, "pi_name": pi[0]["name"] if pi else "",
            "pi_date": pi[0]["posting_date"] if pi else None,
            "group": ("Ambalaj" if frappe.db.get_value("Item", x.item_code, "item_group") == "AMBALAJ" else "Hammadde"),
        })

    # güncel bileşen fiyatlarıyla BOM (teneke hariç)
    yeniden = 0.0
    for c in comps:
        rate = c["pi_rate"] if c["pi_rate"] else (c["cur_vr"] if c["cur_vr"] else c["rate"])
        if c["code"] in ("AMB 0057",):
            continue
        yeniden += c["qty"] * rate

    wb = Workbook()

    # 1 ÖZET
    ws = wb.active
    ws.title = "Özet"
    r = 1
    ws["A1"] = "ELMA DOLGU 5/1 TENKELİ MAMUL — BİRİM MALİYET ANALİZİ"
    ws["A1"].font = Font(bold=True, size=14)
    r = 3
    rows = [
        ("Ürün Kodu", IT),
        ("Ürün Adı", item["item_name"]),
        ("Ürün Grubu", item["item_group"]),
        ("Stok Birimi", item["stock_uom"]),
        ("Hesaplama Birimi", "1 adet 5/1 kg teneke"),
        ("Güncel Stok Birim Maliyeti (ağırlıklı)", round(vr, 2)),
        ("Son Üretim Birim Maliyeti", "YOK — hiç Manufacture kaydı yok"),
        ("Son Üretim Tarihi", "YOK"),
        ("Aktif BOM Teorik Birim Maliyeti", round(float(bom.total_cost), 2)),
        ("BOM (güncel bileşen fiyatlarıyla, teneke hariç)", round(yeniden, 2)),
        ("Maliyette Anormal Durum", "VAR — güncel değerleme, BOM'un %122 üzerinde"),
        ("Muhtemel Kök Neden", "MAT-RECO-2026-00144 (19.10.2026) ile stok 0 TL'den 447,00 TL/adet değerlemeye çekilmiş; üretim/alış dayanağı yok"),
        ("Rapor Tarihi", str(frappe.utils.nowdate())),
    ]
    for k, v in rows:
        ws.cell(row=r, column=1, value=k).font = BOLD
        c = ws.cell(row=r, column=2, value=v)
        if isinstance(v, (int, float)):
            c.number_format = "#,##0.00"
        r += 1
    ws.column_dimensions["A"].width = 48
    ws.column_dimensions["B"].width = 95

    # 2 ADAYLAR
    ws = wb.create_sheet("Ürün Adayları")
    r = _s(ws, 1, ["Ürün Kodu", "Ürün Adı", "Grup", "Birim", "Stok", "Üretim Kaydı", "Durum"], fill=HDR)
    ws["A1"].font = ws["B1"].font = ws["C1"].font = ws["D1"].font = ws["E1"].font = ws["F1"].font = ws["G1"].font = WHITE
    cand = ["MME 0007", "MME 0012", "MME 0014", "MMD 0002", "MME 0011"]
    for c in cand:
        d = frappe.db.get_value("Item", c, ["item_name", "item_group", "stock_uom"], as_dict=True)
        st = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) FROM tabBin WHERE item_code=%s", c)[0][0]
        n = frappe.db.sql("SELECT COUNT(*) FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name WHERE se.docstatus=1 AND se.purpose='Manufacture' AND d.item_code=%s", c)[0][0]
        dur = "Stoklu — tek aktif 5/1 elma ürünü" if st else "Stok yok, üretim yok"
        r = _s(ws, r, [c, d["item_name"], d["item_group"], d["stock_uom"], st, n, dur], fmt=None)
    for i, w in enumerate([14, 52, 14, 10, 12, 14, 34], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # 3 STOK
    ws = wb.create_sheet("Stok")
    r = _s(ws, 1, ["Depo", "Mevcut Stok", "Birim", "Valuation Rate", "Toplam Stok Değeri"], fill=HDR)
    for i in range(1, 6):
        ws.cell(row=1, column=i).font = WHITE
    for b in bins:
        r = _s(ws, r, [b["warehouse"], float(b["actual_qty"]), item["stock_uom"], float(b["valuation_rate"]), float(b["stock_value"])], fmt="#,##0.00")
    r = _s(ws, r, ["TOPLAM / AĞIRLIKLI", tq, item["stock_uom"], round(vr, 4), tv], fill=SUB, bold=True, fmt="#,##0.00")
    for i, w in enumerate([28, 14, 10, 18, 20], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # 4 MALİYET İÇERİĞİ
    ws = wb.create_sheet("Maliyet İçeriği")
    r = _s(ws, 1, ["Grup", "Ürün Kodu", "Ürün Adı", "Miktar", "Birim", "BOM Rate", "BOM Tutar", "Son Alış", "Alış Belgesi", "Güncel VR"], fill=HDR)
    for i in range(1, 11):
        ws.cell(row=1, column=i).font = WHITE
    for c in comps:
        r = _s(ws, r, [c["group"], c["code"], c["name"], c["qty"], c["uom"], c["rate"], c["amount"],
                       c["pi_rate"] if c["pi_rate"] is not None else "alış yok", c["pi_name"] or "-", round(c["cur_vr"], 4)],
               fmt="#,##0.0000")
    r = _s(ws, r, ["TOPLAM BOM", "", "", "", "", "", round(sum(c["amount"] for c in comps), 4), "", "", ""], fill=SUB, bold=True, fmt="#,##0.0000")
    r += 1
    r = _s(ws, r, ["GRUP ÖZETİ", "Hammadde", "Ambalaj", "İşçilik/Operasyon", "TOPLAM"], fill=HDR)
    for i in range(1, 6):
        ws.cell(row=r - 1, column=i).font = WHITE
    hm = sum(c["amount"] for c in comps if c["group"] == "Hammadde")
    amb = sum(c["amount"] for c in comps if c["group"] == "Ambalaj")
    r = _s(ws, r, ["Tutar (TL)", round(hm, 4), round(amb, 4), 0.0, round(hm + amb, 4)], fmt="#,##0.0000")
    r = _s(ws, r, ["Teneke başına (TL/adet)", round(hm, 4), round(amb, 4), 0.0, round(hm + amb, 4)], fmt="#,##0.0000")
    for i, w in enumerate([16, 14, 44, 10, 8, 12, 14, 12, 24, 12], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # 5 KARŞILAŞTIRMA
    ws = wb.create_sheet("Karşılaştırma")
    r = _s(ws, 1, ["Maliyet Kaynağı", "TL / Adet", "Fark (TL)", "Fark (%)"], fill=HDR)
    for i in range(1, 5):
        ws.cell(row=1, column=i).font = WHITE
    r = _s(ws, r, ["Güncel ERPNext Valuation Rate", round(vr, 2), "", ""], fmt="#,##0.00")
    r = _s(ws, r, ["Son Üretim Gerçek Birim Maliyeti", "YOK", "-", "-"])
    r = _s(ws, r, ["Aktif BOM Teorik (kayıtlı)", round(float(bom.total_cost), 2), round(vr - float(bom.total_cost), 2),
                   round((vr - float(bom.total_cost)) / float(bom.total_cost) * 100, 1)], fmt="#,##0.00")
    r = _s(ws, r, ["BOM — güncel bileşen fiyatlarıyla (teneke hariç)", round(yeniden, 2), round(vr - yeniden, 2),
                   round((vr - yeniden) / yeniden * 100, 1)], fmt="#,##0.00")
    for i, w in enumerate([46, 14, 14, 12], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # 6 KONTROLLER
    ws = wb.create_sheet("Kontroller")
    r = _s(ws, 1, ["Kontrol", "Sonuç", "Belge / Kanıt"], fill=HDR)
    for i in range(1, 4):
        ws.cell(row=1, column=i).font = WHITE
    checks = [
        ("Yanlış BOM miktarı", "Uygun", "BOM-MME 0007-001: 1 adet için 4,8 kg elma, 0,5 kg şeker"),
        ("Yanlış UOM / conversion", "Sorun yok", "Mamul ADET, bileşenler Kg; BOM quantity 1"),
        ("Teneke maliyeti", "HATALI / EKSİK", "AMB 0057 BOM rate = 0,00; hiç alış faturası yok; stok 0"),
        ("Kapak maliyeti", "Şüpheli", "AMB 0075 BOM rate = 1,00; alış faturası yok; son SLE incoming 0"),
        ("Etiket BOM'da yok", "EKSİK", "AMB 0121 KÜP ELMA MEYVELİ DOLGU ETİKETİ BOM'da tanımsız"),
        ("Elma fiyatı", "Eski fiyat", "BOM 35,00 TL/kg; son alış 40,00 TL/kg (ACC-PINV-2026-01122, 28.09.2026)"),
        ("Şeker fiyatı", "Eski fiyat", "BOM 20,00 TL/kg; son alış 39,4059 TL/kg (ACC-PINV-2026-00930, 28.09.2026)"),
        ("Aroma fiyatı", "Eski fiyat", "BOM 565,88 TL/kg; son alış 864,16 TL/kg (ACC-PINV-2026-00910, 24.09.2026)"),
        ("Aynı hammadde iki kez", "Yok", "BOM kalemleri tekil"),
        ("Stock Reconciliation", "KRİTİK", "MAT-RECO-2026-00144 (19.10.2026): 4.129 adet 0 TL → 447,00 TL/adet (+1.845.663 TL)"),
        ("Açılış stoğu", "0 TL", "MAT-RECO-2026-00006 (08.05.2026): 6.607 adet, değer 0"),
        ("Negatif stok", "Yok", "qty_after_transaction hiç negatife düşmemiş"),
        ("Üretim Stock Entry", "YOK", "Hiç Manufacture kaydı ve Work Order yok"),
        ("Repost Item Valuation", "YOK", "Kayıt bulunmuyor"),
        ("Satış fiyatı referansı", "447 ≈ 880 TL satışın %50,8'i", "Son satış ACC-SINV-2026-00738 (26.10.2026) 880,00 TL"),
    ]
    for c in checks:
        r = _s(ws, r, list(c))
    for i, w in enumerate([34, 30, 92], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # 7 SLE
    ws = wb.create_sheet("Stok Hareketleri")
    r = _s(ws, 1, ["Tarih", "Saat", "Belge Türü", "Belge No", "Depo", "Miktar", "Kalan", "Giriş Fiyatı", "Valuation Rate", "Değer Etkisi"], fill=HDR)
    for i in range(1, 11):
        ws.cell(row=1, column=i).font = WHITE
    for s in frappe.db.sql("""SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty,
                                     qty_after_transaction, incoming_rate, valuation_rate, stock_value_difference
                              FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
                              ORDER BY posting_date, posting_time, creation""", IT, as_dict=True):
        r = _s(ws, r, [str(s["posting_date"]), str(s["posting_time"])[:8], s["voucher_type"], s["voucher_no"], s["warehouse"],
                       float(s["actual_qty"]), float(s["qty_after_transaction"]), float(s["incoming_rate"]),
                       float(s["valuation_rate"]), float(s["stock_value_difference"])], fmt="#,##0.00")
    for i, w in enumerate([12, 10, 22, 24, 24, 10, 10, 12, 14, 14], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # 8 YÖNTEM
    ws = wb.create_sheet("Yöntem")
    r = 1
    ws["A1"] = "YÖNTEM VE KISITLAR"
    ws["A1"].font = Font(bold=True, size=12)
    r = 3
    notes = [
        "Kaynak: ERPNext tabItem, tabBin, tabStock Ledger Entry, tabBOM, tabStock Entry, tabPurchase Invoice, tabSales Invoice.",
        "Hiçbir kayıt değiştirilmedi; yalnızca okuma yapıldı.",
        "Bu mamul için hiç üretim (Manufacture) kaydı yoktur; 'son üretim maliyeti' hesaplanamamıştır.",
        "Güncel değerleme 447,00 TL/adet, 19.10.2026 tarihli MAT-RECO-2026-00144 stok mutabakatıyla atanmıştır.",
        "BOM maliyeti Frappe'nin kayıtlı kalem rate'leriyle hesaplanmıştır (rm_cost_as_per = Valuation Rate).",
        "BOM'da teneke (AMB 0057) 0,00 TL ve kapak (AMB 0075) 1,00 TL'dir; alış faturası bulunmadığı için gerçek ambalaj maliyeti doğrulanamamıştır.",
        "Etiket (AMB 0121) BOM'da tanımlı değildir.",
        "Ürün adı '5/1 Kg Tenekede Elma Püre' ile birebir eşleşen mamul yoktur; en yakın ve tek stoklu 5/1 teneke elma ürünü MME 0007'dir.",
        "Elma püreli dolgu ürünleri (MME 0001 15 kg kova, MME 0003 7 kg kova) farklı ambalajda olduğu için kapsam dışı bırakılmıştır.",
    ]
    for n in notes:
        ws.cell(row=r, column=1, value="• " + n).alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    ws.column_dimensions["A"].width = 150

    path = "/home/frappe/furisan_elma_dolgu_5-1_teneke_birim_maliyet.xlsx"
    wb.save(path)

    print("### SONUÇ")
    print("| ürün:", IT, "|", item["item_name"])
    print("| stok:", tq, "adet /", round(tv, 2), "TL | VR:", round(vr, 2))
    print("| BOM:", round(float(bom.total_cost), 4), "| güncel bileşenlerle:", round(yeniden, 4))
    print("| fark:", round(vr - float(bom.total_cost), 2), "TL", round((vr - float(bom.total_cost)) / float(bom.total_cost) * 100, 1), "%")
    print("| HM:", round(hm, 4), "| AMB:", round(amb, 4))
    print("| dosya:", path)
    return {}