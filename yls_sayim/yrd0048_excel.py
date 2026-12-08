import frappe
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

CUT = "2026-09-25"
ITEM = "YRD 0048"
XLSX = "/home/frappe/YRD0048_25Eylul_Mutabakat.xlsx"

HDR_FILL = PatternFill("solid", fgColor="1F4E78")
HDR_FONT = Font(bold=True, color="FFFFFF")


def _hdr(ws, vals):
    ws.append(vals)
    r = ws.max_row
    for c in range(1, len(vals) + 1):
        cell = ws.cell(row=r, column=c)
        cell.fill = HDR_FILL
        cell.font = HDR_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")


def execute():
    now = frappe.utils.now()
    inames = {r["name"]: r["item_name"] for r in frappe.db.sql(
        "SELECT name, item_name FROM `tabItem`", as_dict=True)}
    item_name = inames.get(ITEM, ITEM)

    rows = frappe.db.sql("""
        SELECT sle.posting_date pd, sle.voucher_no vn, sle.creation cr, se.stock_entry_type sety,
               se.work_order wo, wo.production_item pi, ROUND(-sle.actual_qty, 4) kg
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND sle.voucher_type = 'Stock Entry'
        LEFT JOIN `tabWork Order` wo ON wo.name = se.work_order
        WHERE sle.item_code = %s AND sle.is_cancelled = 0 AND sle.actual_qty < 0 AND sle.posting_date <= %s
        ORDER BY sle.posting_date, sle.creation""", (ITEM, CUT), as_dict=True)
    total = round(sum(float(r.kg) for r in rows), 4)
    print("TOTAL|", total, "| satir=", len(rows))

    agg = {}
    for r in rows:
        k = r.pi or "(tanimsiz)"
        a = agg.setdefault(k, {"kg": 0.0, "n": 0})
        a["kg"] += float(r.kg)
        a["n"] += 1
    for k in sorted(agg, key=lambda x: -agg[x]["kg"]):
        print("AGG|", k, "|", round(agg[k]["kg"], 4), "| n=", agg[k]["n"])

    mml = [r for r in rows if r.pi == "MML 0006"]
    kova = {}
    if mml:
        for d in frappe.db.sql("""
            SELECT d.parent p, SUM(d.qty) q FROM `tabStock Entry Detail` d
            WHERE d.parent IN %(p)s AND d.item_code = 'MML 0006' AND IFNULL(d.t_warehouse,'') != ''
            GROUP BY d.parent""", {"p": [r.vn for r in mml]}, as_dict=True):
            kova[d.p] = float(d.q)
    mml_kg = round(sum(float(r.kg) for r in mml), 4)
    mml_kova = round(sum(kova.get(r.vn, 0) for r in mml), 4)
    print("MML| kg=", mml_kg, "| kova=", mml_kova, "| n=", len(mml))
    for r in mml:
        print("MMLROW|", r.pd, "|", r.vn, "|", r.wo, "| kova=", kova.get(r.vn), "| kg=", r.kg)

    wb = Workbook()

    ws = wb.active
    ws.title = "Özet"
    ws.append([f"YRD 0048 – {item_name} · 25.09.2026 itibarıyla tüketim mutabakatı"])
    ws.append([f"Rapor: {now[:16]} · Kaynak: furisan.local ERPNext · Filtre: onaylı (docstatus=1) ve iptal edilmemiş "
               f"(is_cancelled=0) Stock Ledger satırları; posting_date <= 25.09.2026; tüm depolar"])
    ws.append([])
    _hdr(ws, ["Ürün", "Ürün Adı", "Tüketim (kg)", "Satır"])
    for k in sorted(agg, key=lambda x: -agg[x]["kg"]):
        ws.append([k, inames.get(k, ""), round(agg[k]["kg"], 4), agg[k]["n"]])
    ws.append(["TOPLAM", "", total, sum(a["n"] for a in agg.values())])
    ws.append([])
    ws.append(["Kontrol: İddia edilen 122,1 kg toplamla eşleşmiyor — bulunan toplam " + str(total) + " kg."])
    ws.append(["En yakın kırılım: MML 0006 (parçacıklı elma) = " + str(mml_kg) + " kg; fark 0,7 kg (fiş dökümü 'MML 0006' sayfasında)."])
    ws.append(["Not: 25.09.2026 sonrası hareketler kapsam dışıdır."])
    for w, c in [(16, 1), (52, 2), (14, 3), (8, 4)]:
        ws.column_dimensions[get_column_letter(w)].width = c

    ws2 = wb.create_sheet("MML 0006")
    _hdr(ws2, ["Tarih", "Üretim Fişi", "İş Emri", "Üretim (kova)", "Avicel (kg)"])
    for r in mml:
        ws2.append([str(r.pd), r.vn, r.wo, kova.get(r.vn), float(r.kg)])
    ws2.append(["TOPLAM", "", "", mml_kova, mml_kg])
    ws2.append([])
    ws2.append(["Ortalama: " + str(round(mml_kg / mml_kova, 4)) + " kg/kova · BOM referansı: 0,045 kg/kova (14,5 kg / 320 kova)"])
    for w, c in [(12, 1), (24, 2), (26, 3), (14, 4), (12, 5)]:
        ws2.column_dimensions[get_column_letter(w)].width = c

    ws3 = wb.create_sheet("Tüm Tüketim (<=25.09)")
    _hdr(ws3, ["Tarih", "Fiş", "Tür", "İş Emri", "Ürün", "Ürün Adı", "Kg"])
    for r in rows:
        ws3.append([str(r.pd), r.vn, r.sety or "-", r.wo or "-", r.pi or "-",
                    inames.get(r.pi or "", ""), float(r.kg)])
    ws3.append(["TOPLAM", "", "", "", "", "", total])
    for w, c in [(12, 1), (24, 2), (12, 3), (26, 4), (14, 5), (48, 6), (10, 7)]:
        ws3.column_dimensions[get_column_letter(w)].width = c

    wb.save(XLSX)
    print("EXCEL|", XLSX)
    print("DONE|", frappe.utils.now())