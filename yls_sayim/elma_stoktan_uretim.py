import frappe
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

CODES = ["MME 0001", "MME 0003"]
XLSX = "/home/frappe/Elma_Pureli_Dolgu_Uretime_Cekilen.xlsx"
PROD_TYPES = ("Manufacture", "Material Consumption for Manufacture", "Material Transfer for Manufacture")


def execute():
    now = frappe.utils.now()
    print("NOW|", now)
    print("FILTRE| urun=MME 0001,MME 0003 | docstatus=1 | iptal=0 | tum tarihler")

    items = {r["name"]: r["item_name"] for r in frappe.db.sql(
        "SELECT name, item_name FROM `tabItem` WHERE name IN %(c)s", {"c": CODES}, as_dict=True)}
    for k, v in sorted(items.items()):
        print("ITEM|", k, "|", v)

    batches = frappe.db.sql("""
        SELECT name, item, batch_qty, manufacturing_date FROM `tabBatch`
        WHERE item IN %(c)s ORDER BY item, name""", {"c": CODES}, as_dict=True)
    bl = [b["name"] for b in batches]
    bmap = {b["name"]: b for b in batches}
    print("BATCH_TOPLAM|", len(batches))

    rows = frappe.db.sql("""
        SELECT sbe.batch_no, sbe.qty, sbe.warehouse, sbe.is_outward,
               sabb.voucher_type vt, sabb.voucher_no vn, sabb.creation bcr
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
        WHERE sbe.batch_no IN %(b)s
          AND sabb.docstatus = 1 AND IFNULL(sabb.is_cancelled,0) = 0
          AND IFNULL(sbe.is_cancelled,0) = 0
        ORDER BY sbe.batch_no, sabb.creation, sbe.idx""", {"b": bl}, as_dict=True)
    print("AKTIF_HAREKET|", len(rows))

    se_nos = sorted({r["vn"] for r in rows if r["vt"] == "Stock Entry" and r["vn"]})
    se_map = {r["name"]: r for r in frappe.db.sql("""
        SELECT name, stock_entry_type, posting_date, work_order FROM `tabStock Entry`
        WHERE name IN %(n)s""", {"n": se_nos}, as_dict=True)}

    outs = defaultdict(list)
    for r in frappe.db.sql("""
        SELECT sabb.voucher_no vn, sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Bundle` sabb
        JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sabb.name
        WHERE sabb.voucher_type = 'Stock Entry' AND sabb.voucher_no IN %(n)s
          AND sabb.docstatus = 1 AND IFNULL(sabb.is_cancelled,0) = 0
          AND IFNULL(sbe.is_cancelled,0) = 0 AND sbe.qty > 0
          AND sabb.item_code IN ('MME 0001','MME 0003')
        ORDER BY sabb.voucher_no, sabb.idx""", {"n": se_nos}, as_dict=True):
        outs[r["vn"]].append(f"{r['batch_no']} x{float(r['qty']):g}")

    cons = [r for r in rows if r["vt"] == "Stock Entry" and float(r["qty"] or 0) < 0
            and (se_map.get(r["vn"]) or {}).get("stock_entry_type") in PROD_TYPES]
    per = defaultdict(list)
    for r in cons:
        per[r["batch_no"]].append(r)

    print("== STOKTAN URETIME CEKILEN PARTILER ==")
    total = 0.0
    for b in sorted(per):
        s = sum(float(r["qty"]) for r in per[b])
        total += -s
        print(f"CONS_B| {bmap[b]['item']} | {b} | satir={len(per[b])} | cekilen={-s:g}")
        for r in sorted(per[b], key=lambda x: str(x["bcr"])):
            se = se_map.get(r["vn"]) or {}
            print("   |", se.get("posting_date"), "|", r["vn"], "| WO:", se.get("work_order"),
                  "|", f"{float(r['qty']):g}", "|", r["warehouse"], "| uretilen:", "; ".join(outs.get(r["vn"]) or []))
    print("TOP_CEKILEN|", total)

    print("== NEGATIF HAREKET TIP DAGILIMI ==")
    dd = defaultdict(int)
    for r in rows:
        if float(r["qty"]) < 0:
            st = (se_map.get(r["vn"]) or {}).get("stock_entry_type") if r["vt"] == "Stock Entry" else r["vt"]
            dd[st or "?"] += 1
    for k, v in sorted(dd.items(), key=lambda x: -x[1]):
        print("DIST|", k, "|", v)

    print("== HEDEF PARTI OZET ==")
    for bname in sorted(per):
        rs = [x for x in rows if x["batch_no"] == bname]
        prod = sum(float(x["qty"]) for x in rs if x["vt"] == "Stock Entry"
                   and (se_map.get(x["vn"]) or {}).get("stock_entry_type") == "Manufacture" and float(x["qty"]) > 0)
        cprod = sum(float(x["qty"]) for x in per[bname])
        deliv = sum(float(x["qty"]) for x in rs if x["vt"] in ("Delivery Note", "Sales Invoice"))
        other = sum(float(x["qty"]) for x in rs) - prod - cprod - deliv
        rem = float(bmap[bname]["batch_qty"] or 0)
        print(f"SUM| {bname} | uretim_giris={prod:g} | uretime_cekilen={cprod:g} | sevkiyat={deliv:g} | diger={other:g} | kalan={rem:g} | kontrol={round(prod + cprod + deliv + other - rem, 3)}")

    print("== BIN MUTABAKAT (urun bazli) ==")
    for c in CODES:
        bt = float(frappe.db.sql("SELECT IFNULL(SUM(batch_qty),0) FROM `tabBatch` WHERE item=%s", c)[0][0])
        bn = float(frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) FROM `tabBin` WHERE item_code=%s", c)[0][0])
        print(f"BIN| {c} | parti_toplam={bt:g} | bin={bn:g} | {'OK' if abs(bt - bn) < 0.011 else 'FARK'}")

    # ---------- EXCEL ----------
    wb = Workbook()
    ws = wb.active
    ws.title = "Özet"
    hf = PatternFill("solid", fgColor="1F4E78")
    wf = Font(bold=True, color="FFFFFF")

    ws.append(["Elma Püreli Dolgu — Stoktan Üretime Çekilen Partiler (MME 0001 / MME 0003)"])
    ws.append([f"Rapor tarihi: {now[:16]} · Kaynak: furisan.local ERPNext · Filtre: yalnızca onaylı (docstatus=1) ve iptal edilmemiş SABB/SBE hareketleri, tüm tarihler"])
    ws.append([])
    hdr = ["Parti", "Ürün", "İmal Tarihi", "Çekim Aralığı", "Üretim Girişi (kova)", "Üretime Çekilen (kova)", "Sevkiyat (kova)", "Kalan (kova)"]
    ws.append(hdr)
    r0 = ws.max_row
    for c in range(1, len(hdr) + 1):
        cell = ws.cell(row=r0, column=c)
        cell.fill = hf
        cell.font = wf
        cell.alignment = Alignment(horizontal="center")

    tprod = tcons = tdel = trem = 0.0
    for bname in sorted(per):
        b = bmap[bname]
        rs = [x for x in rows if x["batch_no"] == bname]
        prod = sum(float(x["qty"]) for x in rs if x["vt"] == "Stock Entry"
                   and (se_map.get(x["vn"]) or {}).get("stock_entry_type") == "Manufacture" and float(x["qty"]) > 0)
        cprod = sum(float(x["qty"]) for x in per[bname])
        deliv = sum(float(x["qty"]) for x in rs if x["vt"] in ("Delivery Note", "Sales Invoice"))
        rem = float(b["batch_qty"] or 0)
        dates = sorted({str((se_map.get(x["vn"]) or {}).get("posting_date") or str(x["bcr"])[:10]) for x in per[bname]})
        drange = f"{dates[0]} / {dates[-1]}" if dates else ""
        tprod += prod; tcons += -cprod; tdel += -deliv; trem += rem
        ws.append([bname, items[b["item"]], str(b["manufacturing_date"] or ""), drange, prod, -cprod, -deliv, rem])
    ws.append([])
    ws.append(["TOPLAM", "", "", "", tprod, tcons, tdel, trem])
    for w, c in [(26, 1), (30, 2), (12, 3), (26, 4), (18, 5), (20, 6), (16, 7), (12, 8)]:
        ws.column_dimensions[get_column_letter(w)].width = c
    ws.append([])
    ws.append(["Not: Taslak/iptal edilmiş kalıntı kayıtlar kapsam dışıdır; listedeki partilerin tamamı onaylı hareketlerden doğrulanmıştır."])

    ws2 = wb.create_sheet("Üretime Çekim Detayı")
    hdr2 = ["Tarih", "Parti", "Çekilen (kova)", "Üretim Fişi", "İş Emri", "Üretilen Parti(ler)", "Kaynak Depo"]
    ws2.append(hdr2)
    for c in range(1, len(hdr2) + 1):
        cell = ws2.cell(row=1, column=c)
        cell.fill = hf
        cell.font = wf
        cell.alignment = Alignment(horizontal="center")
    for bname in sorted(per):
        for r in sorted(per[bname], key=lambda x: str(x["bcr"])):
            se = se_map.get(r["vn"]) or {}
            ws2.append([str(se.get("posting_date") or ""), bname, -float(r["qty"]),
                        r["vn"], se.get("work_order") or "", "; ".join(outs.get(r["vn"]) or []), r["warehouse"]])
    for w, c in [(12, 1), (24, 2), (14, 3), (22, 4), (26, 5), (48, 6), (20, 7)]:
        ws2.column_dimensions[get_column_letter(w)].width = c

    ws3 = wb.create_sheet("Parti Hareketleri")
    hdr3 = ["Parti", "Tarih", "İşlem", "Evrak No", "İş Emri", "Giren (kova)", "Çıkan (kova)", "Depo"]
    ws3.append(hdr3)
    for c in range(1, len(hdr3) + 1):
        cell = ws3.cell(row=1, column=c)
        cell.fill = hf
        cell.font = wf
        cell.alignment = Alignment(horizontal="center")
    for bname in sorted(per):
        for r in sorted([x for x in rows if x["batch_no"] == bname], key=lambda x: str(x["bcr"])):
            se = se_map.get(r["vn"]) or {}
            q = float(r["qty"])
            if r["vt"] == "Stock Entry":
                st = se.get("stock_entry_type") or "?"
                lbl = ("Üretim girişi" if q > 0 else "Üretime çekim") if st == "Manufacture" else st
            else:
                lbl = r["vt"]
            ws3.append([bname, str(se.get("posting_date") or str(r["bcr"])[:10]), lbl, r["vn"],
                        se.get("work_order") or "", q if q > 0 else None, -q if q < 0 else None, r["warehouse"]])
    for w, c in [(24, 1), (12, 2), (16, 3), (24, 4), (26, 5), (14, 6), (14, 7), (20, 8)]:
        ws3.column_dimensions[get_column_letter(w)].width = c

    wb.save(XLSX)
    print("EXCEL|", XLSX)
    print("DONE|", frappe.utils.now())