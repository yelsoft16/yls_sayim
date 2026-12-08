import frappe
from collections import defaultdict

CODES = ["MME 0001", "MME 0003"]


def execute():
    print("NOW|", frappe.utils.now())
    print("== ITEM SCOPE ==")
    for r in frappe.db.sql(
            "SELECT name, item_name, disabled FROM `tabItem` WHERE name IN %(c)s", {"c": CODES}, as_dict=True):
        print("  ITEM|", r.name, "|", r.item_name, "|", "PASIF" if r.disabled else "AKTIF")

    batches = frappe.db.sql(
        """SELECT name, item, batch_qty, manufacturing_date, creation FROM `tabBatch`
           WHERE item IN %(c)s ORDER BY item, name""", {"c": CODES}, as_dict=True)
    bl = [b.name for b in batches]
    print("BATCH_TOPLAM|", len(batches))

    mv = frappe.db.sql(
        """SELECT sbe.parent, sbe.batch_no, sbe.qty, sbe.warehouse, sbe.is_outward, sbe.is_cancelled sbe_c,
                  sabb.item_code, sabb.voucher_type, sabb.voucher_no, sabb.docstatus, sabb.is_cancelled sbb_c,
                  sabb.type_of_transaction
           FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
           WHERE sbe.batch_no IN %(b)s
           ORDER BY sbe.batch_no, sbe.idx""", {"b": bl}, as_dict=True)
    print("MOVES|", len(mv))

    se_nos = sorted({m.voucher_no for m in mv if m.voucher_type == "Stock Entry" and m.voucher_no})
    dn_nos = sorted({m.voucher_no for m in mv if m.voucher_type == "Delivery Note" and m.voucher_no})
    si_nos = sorted({m.voucher_no for m in mv if m.voucher_type == "Sales Invoice" and m.voucher_no})
    se_map = {r.name: r for r in frappe.db.sql(
        "SELECT name, stock_entry_type, purpose, posting_date, work_order, docstatus, is_return FROM `tabStock Entry` WHERE name IN %(n)s", {"n": se_nos}, as_dict=True)} if se_nos else {}
    dn_map = {r.name: r for r in frappe.db.sql(
        "SELECT name, posting_date, customer_name, docstatus, is_return FROM `tabDelivery Note` WHERE name IN %(n)s", {"n": dn_nos}, as_dict=True)} if dn_nos else {}
    si_map = {r.name: r for r in frappe.db.sql(
        "SELECT name, posting_date, customer_name, docstatus, is_return FROM `tabSales Invoice` WHERE name IN %(n)s", {"n": si_nos}, as_dict=True)} if si_nos else {}

    byb = defaultdict(list)
    for m in mv:
        byb[m.batch_no].append(m)

    rework_list = []
    multiprod = []
    cancel_list = []
    for b in batches:
        rows = byb.get(b.name, [])
        tot_active = sum(float(r.qty) for r in rows if r.sbb_c == 0 and r.docstatus == 1 and r.sbe_c == 0)
        n_prod = 0
        rework = False
        ctrail = []
        for r in rows:
            if r.sbb_c or r.docstatus == 2 or r.sbe_c:
                ctrail.append(r)
            else:
                if r.voucher_type == "Stock Entry":
                    setype = (se_map.get(r.voucher_no) or {}).get("stock_entry_type")
                    if setype == "Manufacture" and float(r.qty) > 0 and not r.is_outward:
                        n_prod += 1
                    if setype in ("Manufacture", "Material Consumption for Manufacture") and (r.is_outward or float(r.qty) < 0):
                        rework = True
        rec = "" if abs(tot_active - float(b.batch_qty or 0)) < 0.011 else " !MUTABAKAT!"
        print()
        print(f"BATCH| {b.item} | {b.name} | stok={b.batch_qty} | imal={b.manufacturing_date} | aktif={round(tot_active,3)}{rec} | uretimKayit={n_prod} {'REWORK' if rework else ''}")
        for r in rows:
            if r.voucher_type == "Stock Entry":
                sm = se_map.get(r.voucher_no) or {}
                st, wo, date = sm.get("stock_entry_type") or "?", sm.get("work_order") or "", sm.get("posting_date")
                extra = f"WO={wo}" if wo else ""
            elif r.voucher_type == "Delivery Note":
                dm = dn_map.get(r.voucher_no) or {}
                date, extra = dm.get("posting_date"), (dm.get("customer_name") or "")[:34]
            elif r.voucher_type == "Sales Invoice":
                sm2 = si_map.get(r.voucher_no) or {}
                date, extra = sm2.get("posting_date"), (sm2.get("customer_name") or "")[:34]
            else:
                date, extra = "?", ""
            cen = " [IPTAL]" if (r.sbb_c or r.docstatus == 2 or r.sbe_c) else ""
            print(f"   MV| {date} | {r.voucher_type}/{st} | {r.voucher_no}{cen} | {r.warehouse} | {r.qty} | out={r.is_outward} | {extra}")
        if rework:
            rework_list.append(b.name)
        if n_prod > 1:
            multiprod.append((b.name, n_prod))
        if ctrail:
            cancel_list.append(b.name)

    print()
    print("== OZET ==")
    print("REWORK_PARTILER|", rework_list or "(yok)")
    print("COKLU_URETIM|", multiprod or "(yok)")
    print("IPTAL_IZI_OLAN|", cancel_list or "(yok)")

    print()
    print("== IPTAL/AMEND FIŞLER (bu ürünler) ==")
    pairs = frappe.db.sql(
        """SELECT se.name, se.stock_entry_type, se.posting_date, se.docstatus, se.amended_from, se.creation, se.work_order
           FROM `tabStock Entry` se
           WHERE EXISTS (SELECT 1 FROM `tabStock Entry Detail` sed WHERE sed.parent=se.name AND sed.item_code IN %(c)s)
             AND (se.docstatus=2 OR se.amended_from IS NOT NULL)
           ORDER BY se.creation DESC""", {"c": CODES}, as_dict=True)
    for p in pairs:
        print(f"SE| {p.name} | {p.stock_entry_type} | pd={p.posting_date} | ds={p.docstatus} | amend={p.amended_from} | WO={p.work_order or '-'} | cr={p.creation}")
        for d in frappe.db.sql(
                """SELECT idx, item_code, qty, s_warehouse, t_warehouse, serial_and_batch_bundle
                   FROM `tabStock Entry Detail` WHERE parent=%s AND item_code IN %s ORDER BY idx""",
                (p.name, tuple(CODES)), as_dict=True):
            bstr = ""
            if d.serial_and_batch_bundle:
                bh = frappe.db.sql(
                    "SELECT batch_no, qty, is_outward FROM `tabSerial and Batch Entry` WHERE parent=%s ORDER BY idx",
                    d.serial_and_batch_bundle, as_dict=True)
                bstr = " | ".join(f"{x.batch_no}:{x.qty}{'(out)' if x.is_outward else ''}" for x in bh)
            print(f"   ROW| {d.idx} | {d.item_code} | {d.qty} | {d.s_warehouse} -> {d.t_warehouse} | {bstr}")

    print()
    print("== TASLAK SE (bu ürünler) ==")
    drafts = frappe.db.sql(
        """SELECT se.name, se.stock_entry_type, se.posting_date, se.creation, se.owner
           FROM `tabStock Entry` se
           WHERE se.docstatus=0
             AND EXISTS (SELECT 1 FROM `tabStock Entry Detail` sed WHERE sed.parent=se.name AND sed.item_code IN %(c)s)
           ORDER BY se.creation DESC""", {"c": CODES}, as_dict=True)
    for d in drafts:
        print("DRAFT|", d.name, "|", d.stock_entry_type, "| pd=", d.posting_date, "| cr=", d.creation, "|", d.owner)
        for r in frappe.db.sql(
                """SELECT idx, item_code, qty, s_warehouse, t_warehouse FROM `tabStock Entry Detail`
                   WHERE parent=%s AND item_code IN %s ORDER BY idx""", (d.name, tuple(CODES)), as_dict=True):
            print("   DR|", r.idx, "|", r.item_code, "|", r.qty, "|", r.s_warehouse, "->", r.t_warehouse)
    print("TASLAK_TOPLAM|", len(drafts))
    print("DONE|", frappe.utils.now())