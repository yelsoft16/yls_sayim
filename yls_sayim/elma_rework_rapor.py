import frappe
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

CODES = ["MME 0001", "MME 0003"]
XLSX = "/home/frappe/MME_Tekrar_Islenen_Partiler.xlsx"


def _kind(m, se_map):
    if m["voucher_type"] == "Stock Entry":
        st = (se_map.get(m["voucher_no"]) or {}).get("stock_entry_type") or "?"
        q = float(m["qty"] or 0)
        if st == "Manufacture":
            return "Üretim girişi" if q > 0 else "Tekrar işleme (üretimde tüketim)"
        return st
    return m["voucher_type"]


def execute():
    now = frappe.utils.now()
    print("NOW|", now)

    batches = frappe.db.sql(
        """SELECT name, item, batch_qty, manufacturing_date FROM `tabBatch`
           WHERE item IN %(c)s ORDER BY item, name""", {"c": CODES}, as_dict=True)
    bl = [b["name"] for b in batches]

    mv = frappe.db.sql(
        """SELECT sbe.batch_no, sbe.qty, sabb.voucher_type, sabb.voucher_no, sabb.creation bcr
           FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
           WHERE sbe.batch_no IN %(b)s AND sabb.docstatus=1 AND sabb.is_cancelled=0 AND sbe.is_cancelled=0
           ORDER BY sbe.batch_no, sabb.creation, sbe.idx""", {"b": bl}, as_dict=True)

    se_nos = sorted({m["voucher_no"] for m in mv if m["voucher_no"] and m["voucher_type"] == "Stock Entry"})
    se_map, wo_map = {}, {}
    outs = defaultdict(list)
    if se_nos:
        for r in frappe.db.sql(
                """SELECT name, stock_entry_type, posting_date, work_order FROM `tabStock Entry`
                   WHERE name IN %(n)s""", {"n": se_nos}, as_dict=True):
            se_map[r["name"]] = r
        wos = sorted({r["work_order"] for r in se_map.values() if r["work_order"]})
        for r in frappe.db.sql(
                "SELECT name, production_item, qty FROM `tabWork Order` WHERE name IN %(n)s",
                {"n": wos}, as_dict=True) if wos else []:
            wo_map[r["name"]] = r
        for r in frappe.db.sql(
                """SELECT parent, item_code, qty FROM `tabStock Entry Detail`
                   WHERE parent IN %(n)s AND qty > 0 ORDER BY parent, idx""", {"n": se_nos}, as_dict=True):
            outs[r["parent"]].append(f"{r['item_code']} x{r['qty']:g}")

    vmap = {}
    other = sorted({m["voucher_no"] for m in mv if m["voucher_no"] and m["voucher_type"] in ("Delivery Note", "Sales Invoice")})
    if other:
        for dt in ("Delivery Note", "Sales Invoice"):
            for r in frappe.db.sql(
                    f"SELECT name, posting_date, customer_name FROM `tab{dt}` WHERE name IN %(n)s",
                    {"n": other}, as_dict=True):
                vmap[r["name"]] = r

    byb = defaultdict(list)
    for m in mv:
        byb[m["batch_no"]].append(m)

    rework = []
    for b in batches:
        rows = byb.get(b["name"], [])
        prod = sum(float(m["qty"]) for m in rows
                   if m["voucher_type"] == "Stock Entry"
                   and (se_map.get(m["voucher_no"]) or {}).get("stock_entry_type") == "Manufacture"
                   and float(m["qty"]) > 0)
        cons = sum(float(m["qty"]) for m in rows
                   if m["voucher_type"] == "Stock Entry"
                   and (se_map.get(m["voucher_no"]) or {}).get("stock_entry_type") == "Manufacture"
                   and float(m["qty"]) < 0)
        if cons < 0:
            rework.append((b, rows, prod, cons))
            print(f"REWORK| {b['item']} | {b['name']} | uretim={prod:g} | tekrar={cons:g} | stok={b['batch_qty']}")

    # ---- Excel ----
    wb = Workbook()
    ws = wb.active
    ws.title = "Özet"
    hdr_fill = PatternFill("solid", fgColor="1F4E78")
    hdr_font = Font(bold=True, color="FFFFFF")

    ws.append(["Tekrar İşlenen Elma Püreli Dolgu Partileri — Furisan ERPNext"])
    ws.append([f"Rapor tarihi: {now[:16]} | Filtre: docstatus=1, iptal=0 | Ürünler: MME 0001, MME 0003 | Tüm dönemler"])
    ws.append([])
    ws.append(["Parti", "Ürün", "İmal Tarihi", "Üretim Girişi (adet)", "Tekrar İşleme Çıkışı (adet)", "Kalan", "Durum"])
    r0 = 4
    for c in range(1, 8):
        cell = ws.cell(row=r0, column=c)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center")
    for b, rows, prod, cons in rework:
        ws.append([b["name"], b["item"], str(b["manufacturing_date"] or ""),
                   prod, cons, float(b["batch_qty"] or 0),
                   "Tamamı üretimde tekrar işlendi" if abs(float(b["batch_qty"] or 0)) < 0.01 else "Kısmen"])
    for w, c in [(26, 1), (14, 2), (12, 3), (18, 4), (24, 5), (10, 6), (34, 7)]:
        ws.column_dimensions[get_column_letter(w)].width = c

    ws2 = wb.create_sheet("Hareket İzi")
    ws2.append(["Parti", "Tarih", "Evrak", "WO", "İşlem", "Miktar", "Karşı Çıktı (üretilen)", "Müşteri"])
    for c in range(1, 9):
        cell = ws2.cell(row=1, column=c)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center")
    for b, rows, prod, cons in rework:
        for m in sorted(rows, key=lambda x: str(x["bcr"])):
            se = se_map.get(m["voucher_no"]) or {}
            vm = vmap.get(m["voucher_no"]) or {}
            date = se.get("posting_date") or vm.get("posting_date") or str(m["bcr"])[:10]
            wo = se.get("work_order") or ""
            woi = wo_map.get(wo) or {}
            wos = f"{wo} → {woi.get('production_item', '')} x{woi.get('qty', '')}" if wo else ""
            oo = "; ".join(outs.get(m["voucher_no"]) or [])
            ws2.append([b["name"], str(date), m["voucher_no"], wos, _kind(m, se_map),
                        float(m["qty"]), oo, (vm.get("customer_name") or "")[:40]])
    for w, c in [(24, 1), (12, 2), (22, 3), (30, 4), (30, 5), (10, 6), (60, 7), (38, 8)]:
        ws2.column_dimensions[get_column_letter(w)].width = c
    for row in ws2.iter_rows(min_row=2):
        row[4].font = Font(bold=(row[4].value == "Tekrar işleme (üretimde tüketim)"))

    wb.save(XLSX)
    print("EXCEL|", XLSX)
    print("REWORK_TOPLAM|", len(rework))
    print("DONE|", frappe.utils.now())