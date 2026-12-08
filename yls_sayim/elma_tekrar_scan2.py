import frappe
from collections import defaultdict

CODES = ["MME 0001", "MME 0003"]


def execute():
    print("NOW|", frappe.utils.now())

    print("== ITEM KONTROL ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, disabled FROM `tabItem`
               WHERE name LIKE 'MME %' OR (item_name LIKE '%%ELMA%%' AND item_name LIKE '%%DOLGU%%')
               ORDER BY name""", as_dict=True):
        print("ITEM|", r.name, "|", r.item_name, "|", "PASIF" if r.disabled else "AKTIF")
    for r in frappe.db.sql(
            """SELECT name, item_name FROM `tabItem` WHERE name IN
               ('YMM 0012','YMM 0018','YMM 0020','YMM 0007','YMM 0001')""", as_dict=True):
        print("YA|", r.name, "|", r.item_name)

    print()
    print("== BOM icinde MME 0001/0003 bilesen mi ==")
    found = False
    for r in frappe.db.sql(
            """SELECT b.name, b.item, b.docstatus, bi.item_code, bi.qty FROM `tabBOM` b
               JOIN `tabBOM Item` bi ON bi.parent=b.name
               WHERE bi.item_code IN %(c)s ORDER BY b.item""", {"c": CODES}, as_dict=True):
        found = True
        print("BOM|", r.name, "| urun:", r.item, "| ds:", r.docstatus, "| bilesen:", r.item_code, "| qty:", r.qty)
    if not found:
        print("BOM| (bu urunler hicbir BOM'da bilesen degil)")

    batches = frappe.db.sql(
        """SELECT name, item, batch_qty, manufacturing_date FROM `tabBatch`
           WHERE item IN %(c)s ORDER BY item, name""", {"c": CODES}, as_dict=True)
    bl = [b["name"] for b in batches]
    print("BATCH_TOPLAM|", len(batches))

    mv = frappe.db.sql(
        """SELECT sbe.parent bundle, sbe.batch_no, sbe.qty, sbe.warehouse, sbe.is_outward, sbe.is_cancelled sbe_c,
                  sabb.voucher_type, sabb.voucher_no, sabb.docstatus, sabb.is_cancelled sbb_c,
                  sabb.type_of_transaction m_purpose, sabb.creation bcr
           FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
           WHERE sbe.batch_no IN %(b)s
           ORDER BY sbe.batch_no, sabb.creation, sbe.idx""", {"b": bl}, as_dict=True)
    print("MOVES_TOPLAM|", len(mv))

    se_nos = sorted({m["voucher_no"] for m in mv if m["voucher_no"] and m["voucher_type"] == "Stock Entry"})
    se_map = {r.name: r for r in frappe.db.sql(
        """SELECT name, stock_entry_type, purpose, posting_date, work_order, docstatus, is_return, amended_from
           FROM `tabStock Entry` WHERE name IN %(n)s""", {"n": se_nos}, as_dict=True)}
    outs = defaultdict(list)
    for r in frappe.db.sql(
            """SELECT parent, item_code, qty FROM `tabStock Entry Detail`
               WHERE parent IN %(n)s AND qty > 0 ORDER BY parent, idx""", {"n": se_nos}, as_dict=True):
        outs[r["parent"]].append(f"{r['item_code']} x{r['qty']}")
    wos = sorted({(se_map.get(m["voucher_no"]) or {}).get("work_order") for m in mv if m["voucher_no"]} - {None})
    wo_map = {r.name: r for r in frappe.db.sql(
        "SELECT name, production_item, qty, produced_qty, status FROM `tabWork Order` WHERE name IN %(n)s",
        {"n": wos}, as_dict=True)} if wos else {}

    byb = defaultdict(list)
    for m in mv:
        byb[m["batch_no"]].append(m)

    print()
    print("== PARTI OZET (aktif hareketler kategori bazinda) ==")
    for b in batches:
        rows = byb.get(b["name"], [])
        cats = defaultdict(float)
        nprod = 0
        for m in rows:
            act = (m["docstatus"] == 1 and not m["sbb_c"] and not m["sbe_c"])
            if not act:
                cats["VOID(net)"] += float(m["qty"] or 0)
                continue
            se = se_map.get(m["voucher_no"]) or {}
            st = se.get("stock_entry_type") or m["voucher_type"]
            q = float(m["qty"] or 0)
            if q > 0 and st == "Manufacture":
                cats["URETIM_+"] += q
                nprod += 1
            elif q > 0 and st == "Material Receipt":
                cats["IADE_MR_+"] += q
            elif q > 0:
                cats["DIGER_+"] += q
            elif q < 0 and st in ("Manufacture", "Material Consumption for Manufacture"):
                cats["TEKRAR_MFG_-"] += q
            elif q < 0 and st == "Material Issue":
                cats["ISSUE_-"] += q
            elif q < 0 and m["voucher_type"] == "Delivery Note":
                cats["SEVK_-"] += q
            elif q < 0 and m["voucher_type"] == "Sales Invoice":
                cats["FATURA_-"] += q
            else:
                cats["DIGER_-"] += q
        net_aktif = sum(v for k, v in cats.items() if k != "VOID(net)")
        flag = " <<TEKRAR>>" if cats.get("TEKRAR_MFG_-") else (" <<COK_URETIM>>" if nprod > 1 else "")
        print(f"B| {b['item']} | {b['name']} | stok={b['batch_qty']} | imal={b['manufacturing_date']} | net={round(net_aktif, 2)} | "
              + " ".join(f"{k}={round(v, 1)}" for k, v in sorted(cats.items())) + flag)

    print()
    print("== DETAY: TEKRAR ISLENEN / COK URETIM PARTILER ==")
    for b in batches:
        rows = byb.get(b["name"], [])
        has_cons = False
        nprod = 0
        for m in rows:
            if m["docstatus"] == 1 and not m["sbb_c"] and not m["sbe_c"]:
                se = se_map.get(m["voucher_no"]) or {}
                st = se.get("stock_entry_type")
                if st == "Manufacture" and float(m["qty"] or 0) < 0:
                    has_cons = True
                if st == "Manufacture" and float(m["qty"] or 0) > 0:
                    nprod += 1
        if not has_cons and nprod <= 1:
            continue
        print()
        print(f"### {b['item']} | {b['name']} | stok={b['batch_qty']} | imal={b['manufacturing_date']}")
        for m in sorted(rows, key=lambda x: (str(x["bcr"]))):
            se = se_map.get(m["voucher_no"]) or {}
            st = se.get("stock_entry_type") or "?"
            wo = se.get("work_order") or ""
            woi = wo_map.get(wo) or {}
            ds = "AKTIF" if (m["docstatus"] == 1 and not m["sbb_c"] and not m["sbe_c"]) else "IPTAL/TASLAK"
            o = outs.get(m["voucher_no"]) or []
            oo = "; ".join(o[:5])
            wos_ = f"WO={wo} -> {woi.get('production_item') or ''} x{woi.get('qty') or ''}" if wo else ""
            print(f"  MV| {se.get('posting_date') or str(m['bcr'])[:10]} | {m['voucher_type']}/{st} | {m['voucher_no']} | {ds} | q={m['qty']} out={m['is_outward']} | {m['warehouse']} | {wos_} | cikti: {oo}")

    print()
    print("== VOID/DRAFT/ORPHAN BUNDLE SATIRLARI ==")
    n_odd = 0
    for m in mv:
        if m["docstatus"] != 1 or m["sbb_c"] or m["sbe_c"] or not m["voucher_no"]:
            n_odd += 1
            print(f"  ODD| {m['batch_no']} | {m['bundle']} | vt={m['voucher_type']} vn={m['voucher_no']} | ds={m['docstatus']} sbb_c={m['sbb_c']} sbe_c={m['sbe_c']} | q={m['qty']} out={m['is_outward']} | {m['warehouse']} | prp={m['m_purpose']} | cr={str(m['bcr'])[:19]}")
    print("ODD_TOPLAM|", n_odd)
    print("DONE|", frappe.utils.now())