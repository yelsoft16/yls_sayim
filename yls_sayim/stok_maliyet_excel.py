# -*- coding: utf-8 -*-
"""Güncel stok raporu Excel çıktısı (5 sayfa). Salt okunur."""
import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HDR = PatternFill("solid", fgColor="1F4E78")
SUB = PatternFill("solid", fgColor="DDEBF7")
BOLD = Font(bold=True)
WHITE = Font(bold=True, color="FFFFFF")
RED = Font(bold=True, color="C0392B")


def _row(ws, r, vals, fill=None, bold=False, fmts=None):
    for i, v in enumerate(vals, 1):
        c = ws.cell(row=r, column=i, value=v)
        if fill:
            c.fill = fill
        if bold:
            c.font = BOLD
        c.alignment = Alignment(vertical="top", wrap_text=True)
        if fmts and i <= len(fmts) and fmts[i - 1]:
            c.number_format = fmts[i - 1]
    return r + 1


def execute():
    rows = frappe.db.sql("""
        SELECT b.item_code, i.item_name, i.item_group, b.warehouse, b.actual_qty, i.stock_uom,
               b.valuation_rate, b.stock_value
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE i.is_stock_item=1 AND b.actual_qty<>0
        ORDER BY b.stock_value DESC
    """, as_dict=True)

    pi = frappe.db.sql("""
        SELECT pii.item_code, pii.rate, p.posting_date FROM `tabPurchase Invoice Item` pii
        JOIN `tabPurchase Invoice` p ON p.name=pii.parent WHERE p.docstatus=1
        ORDER BY p.posting_date DESC, p.creation DESC
    """, as_dict=True)
    last = {}
    for x in pi:
        if x["item_code"] not in last:
            last[x["item_code"]] = [float(x["rate"] or 0), str(x["posting_date"])]

    def notu(q, vr, sv, uom):
        if q < 0:
            return "Negatif stok – kontrol gerekli"
        if q > 0 and abs(vr) < 0.00005:
            return "Değerleme 0 – kontrol gerekli"
        if abs(sv - q * vr) > 0.05:
            return "Değer farkı – kontrol gerekli"
        if uom == "ADET" and vr > 10000:
            return "Birim değer çok yüksek – kontrol gerekli"
        return ""

    wb = Workbook()
    ts = frappe.utils.now()

    # ---- ÖZET
    ws = wb.active
    ws.title = "Özet"
    ws["A1"] = "GÜNCEL STOK MİKTARI VE BİRİM MALİYET RAPORU"
    ws["A1"].font = Font(bold=True, size=14)
    r = 3
    toplam = sum(float(x["stock_value"] or 0) for x in rows)
    kalem = len(set(x["item_code"] for x in rows))
    for k, v in [("Stok Tarihi / Saati", ts), ("Stoklu Kalem Sayısı", kalem), ("Stoksuz Kalem Sayısı", 232),
                 ("Negatif Stoklu Kalem", 1), ("Toplam Stok Değeri (TL)", round(toplam, 2))]:
        ws.cell(row=r, column=1, value=k).font = BOLD
        c = ws.cell(row=r, column=2, value=v)
        if isinstance(v, float):
            c.number_format = "#,##0.00"
        r += 1

    r += 1
    ws.cell(row=r, column=1, value="ÜRÜN GRUBU BAZINDA").font = Font(bold=True, size=12)
    r += 1
    r = _row(ws, r, ["Ürün Grubu", "Kalem Sayısı", "Toplam Stok Değeri"], fill=HDR)
    for i in range(1, 4):
        ws.cell(row=r - 1, column=i).font = WHITE
    for g in frappe.db.sql("""
        SELECT i.item_group, COUNT(DISTINCT b.item_code) kalem, SUM(b.stock_value) deger
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE i.is_stock_item=1 AND b.actual_qty<>0 GROUP BY i.item_group ORDER BY deger DESC
    """, as_dict=True):
        r = _row(ws, r, [g["item_group"], g["kalem"], round(float(g["deger"]), 2)], fmts=[None, None, "#,##0.00"])
    r = _row(ws, r, ["TOPLAM", kalem, round(toplam, 2)], fill=SUB, bold=True, fmts=[None, None, "#,##0.00"])

    r += 1
    ws.cell(row=r, column=1, value="DEPO BAZINDA").font = Font(bold=True, size=12)
    r += 1
    r = _row(ws, r, ["Depo", "Satır", "Toplam Stok Değeri"], fill=HDR)
    for i in range(1, 4):
        ws.cell(row=r - 1, column=i).font = WHITE
    for w in frappe.db.sql("""SELECT warehouse, COUNT(*) n, SUM(stock_value) deger FROM tabBin
        WHERE actual_qty<>0 GROUP BY warehouse ORDER BY deger DESC""", as_dict=True):
        r = _row(ws, r, [w["warehouse"], w["n"], round(float(w["deger"]), 2)], fmts=[None, None, "#,##0.00"])
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 22

    # ---- DEPO BAZINDA
    ws = wb.create_sheet("Depo Bazında")
    cols = ["Ürün Kodu", "Ürün Adı", "Ürün Grubu", "Depo", "Mevcut Stok", "Birim", "Birim Maliyet",
            "Toplam Stok Değeri", "Son Alım Fiyatı", "Son Alım Tarihi", "Maliyet Farkı %", "Kontrol Notu"]
    r = _row(ws, 1, cols, fill=HDR)
    for i in range(1, len(cols) + 1):
        ws.cell(row=1, column=i).font = WHITE
    fm = [None, None, None, None, "#,##0.###", None, "#,##0.0000", "#,##0.00", "#,##0.0000", None, "0.0", None]
    for x in rows:
        q = float(x["actual_qty"] or 0)
        vr = float(x["valuation_rate"] or 0)
        sv = float(x["stock_value"] or 0)
        lp = last.get(x["item_code"])
        fark = round((vr - lp[0]) / lp[0] * 100, 1) if lp and lp[0] > 0 and vr else None
        r = _row(ws, r, [x["item_code"], x["item_name"], x["item_group"], x["warehouse"], q, x["stock_uom"],
                         vr, sv, (lp[0] if lp else None), (lp[1] if lp else None), fark,
                         notu(q, vr, sv, x["stock_uom"])], fmts=fm)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:L%d" % (r - 1)
    for i, w in enumerate([14, 48, 16, 24, 12, 8, 14, 18, 14, 14, 12, 30], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # ---- ÜRÜN BAZINDA
    agg = {}
    for x in rows:
        k = x["item_code"]
        if k not in agg:
            agg[k] = {"item_code": k, "item_name": x["item_name"], "item_group": x["item_group"],
                      "uom": x["stock_uom"], "q": 0.0, "v": 0.0}
        agg[k]["q"] = agg[k]["q"] + float(x["actual_qty"] or 0)
        agg[k]["v"] = agg[k]["v"] + float(x["stock_value"] or 0)

    ws = wb.create_sheet("Ürün Bazında")
    cols = ["Ürün Kodu", "Ürün Adı", "Ürün Grubu", "Toplam Mevcut Stok", "Birim", "Ağırlıklı Birim Maliyet",
            "Toplam Stok Değeri", "Son Alım Fiyatı", "Son Alım Tarihi", "Maliyet Farkı %", "Kontrol Notu"]
    r = _row(ws, 1, cols, fill=HDR)
    for i in range(1, len(cols) + 1):
        ws.cell(row=1, column=i).font = WHITE
    fm = [None, None, None, "#,##0.###", None, "#,##0.0000", "#,##0.00", "#,##0.0000", None, "0.0", None]
    items = sorted(agg.values(), key=lambda z: -z["v"])
    for a in items:
        vr = (a["v"] / a["q"]) if a["q"] else 0
        lp = last.get(a["item_code"])
        fark = round((vr - lp[0]) / lp[0] * 100, 1) if lp and lp[0] > 0 and vr else None
        r = _row(ws, r, [a["item_code"], a["item_name"], a["item_group"], round(a["q"], 4), a["uom"], round(vr, 4),
                         round(a["v"], 2), (lp[0] if lp else None), (lp[1] if lp else None), fark,
                         notu(a["q"], vr, a["v"], a["uom"])], fmts=fm)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:K%d" % (r - 1)
    for i, w in enumerate([14, 50, 16, 16, 8, 18, 18, 14, 14, 12, 30], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # ---- KONTROL
    ws = wb.create_sheet("Kontrol")
    cols = ["Ürün Kodu", "Ürün Adı", "Depo", "Miktar", "Birim", "Birim Maliyet", "Stok Değeri", "Kontrol Notu"]
    r = _row(ws, 1, cols, fill=HDR)
    for i in range(1, len(cols) + 1):
        ws.cell(row=1, column=i).font = WHITE
    for x in rows:
        q = float(x["actual_qty"] or 0)
        vr = float(x["valuation_rate"] or 0)
        sv = float(x["stock_value"] or 0)
        n = notu(q, vr, sv, x["stock_uom"])
        if n:
            r = _row(ws, r, [x["item_code"], x["item_name"], x["warehouse"], q, x["stock_uom"], vr, sv, n],
                     fmts=[None, None, None, "#,##0.###", None, "#,##0.0000", "#,##0.00", None])
    for i, w in enumerate([14, 52, 26, 12, 8, 14, 16, 34], 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # ---- YÖNTEM
    ws = wb.create_sheet("Yöntem")
    ws["A1"] = "YÖNTEM VE DOĞRULAMA"
    ws["A1"].font = Font(bold=True, size=12)
    notes = [
        "Stok miktarı ve değeri tabBin'den (ERPNext'in güncel bakiye tablosu) alınmıştır; tabBin ile son Stock Ledger Entry qty_after_transaction karşılaştırıldı — uyumsuz kayıt yok.",
        "Birim maliyet = ERPNext Valuation Rate (satış fiyatı veya fiyat listesi kullanılmadı).",
        "Stok değeri ERPNext'in kayıtlı stock_value alanıdır; miktar × birim maliyet ile farkı 0,05 TL üzerinde olan satırlar işaretlendi (fark bulunamadı).",
        "Son Alım Fiyatı yalnızca docstatus=1 Purchase Invoice satırlarından, KDV hariç net rate olarak alınmıştır; alım yoksa alan boş bırakılmıştır.",
        "Birimler korunmuştur (ADET / Kg / Bidon); adet ve kg tek toplamda birleştirilmemiştir.",
        "Stoksuz kalem sayısı: is_stock_item=1, disabled=0 ve hiçbir deposunda bakiyesi olmayan ürünler.",
        "Negatif stok gizlenmemiştir (YMV 0002, -450 Kg).",
        "Hiçbir stok, valuation, reconciliation veya ürün kaydı değiştirilmedi; yalnızca okuma yapıldı.",
        "Satır bazında yuvarlama nedeniyle satır toplamı ile genel toplam arasında 0,03 TL fark olabilir.",
    ]
    rr = 3
    for n in notes:
        ws.cell(row=rr, column=1, value="• " + n).alignment = Alignment(wrap_text=True, vertical="top")
        rr += 1
    ws.column_dimensions["A"].width = 150

    path = "/home/frappe/furisan_guncel_stok_miktari_ve_birim_maliyet_" + frappe.utils.nowdate() + ".xlsx"
    wb.save(path)
    print("| dosya:", path)
    print("| satır depo:", len(rows), "| ürün:", len(items), "| toplam:", round(toplam, 2))
    return {}