import frappe

KODLAR = ["YRD 0055", "YRD 0032", "YRD 0056"]


def execute():
    print("NOW|", frappe.utils.now())
    for KOD in KODLAR:
        print("=" * 64)
        it = frappe.db.get_value("Item", KOD,
            ["item_name", "stock_uom", "has_batch_no", "has_serial_no", "disabled",
             "item_group", "is_stock_item"], as_dict=True)
        print("ITEM|", KOD, "|", it)
        if not it:
            print("!! TAM AD YOK — YAKIN ADLAR:")
            for r in frappe.db.sql("""SELECT name, disabled FROM `tabItem`
                WHERE name LIKE %(p)s ORDER BY name LIMIT 10""",
                {"p": "YRD%" + KOD.replace("YRD ", "") + "%"}, as_dict=True):
                print("   ?|", dict(r))
            continue
        bins = frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, ordered_qty,
            valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s ORDER BY warehouse""",
            KOD, as_dict=True)
        for b in bins:
            print("  BIN|", dict(b))
        bs = frappe.db.sql("SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE item=%s ORDER BY name",
            KOD, as_dict=True)
        print("BATCH_N|", len(bs), [dict(x) for x in bs[:8]])
        sb_n = frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry` sbe
            JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
            WHERE sbe.item_code=%s""", KOD)[0][0]
        print("SBE_N|", sb_n)
        a = frappe.db.sql("""SELECT COUNT(*) n, IFNULL(SUM(actual_qty),0) q,
            MIN(posting_date) mn, MAX(posting_date) mx FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND is_cancelled=0""", KOD, as_dict=True)[0]
        print("SLE|", dict(a))
        bt = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND is_cancelled=0 AND IFNULL(batch_no,'')!=''""", KOD)[0][0]
        print("SLE_BATCHLI_N|", bt)
        for x in frappe.db.sql("""SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q,
            qty_after_transaction qat, warehouse, batch_no FROM `tabStock Ledger Entry`
            WHERE item_code=%s ORDER BY posting_date DESC, creation DESC LIMIT 8""", KOD, as_dict=True):
            print("  LAST|", dict(x))
        found = 0
        for tbl, det, lab in (("Stock Entry", "tabStock Entry Detail", "SE"),
                              ("Purchase Receipt", "tabPurchase Receipt Item", "PR"),
                              ("Purchase Invoice", "tabPurchase Invoice Item", "PI"),
                              ("Delivery Note", "tabDelivery Note Item", "DN"),
                              ("Material Request", "tabMaterial Request Item", "MR")):
            rr = frappe.db.sql(f"""SELECT DISTINCT p.name FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
                WHERE d.item_code=%s AND p.docstatus=0 LIMIT 10""", KOD)
            if rr:
                found += len(rr)
                print("  DRAFT|", lab, "|", [r[0] for r in rr])
        if not found:
            print("  DRAFT| (yok)")
        rr = frappe.db.sql("""SELECT po.name, po.status, poi.qty, poi.received_qty, poi.warehouse
            FROM `tabPurchase Order` po JOIN `tabPurchase Order Item` poi ON poi.parent=po.name
            WHERE poi.item_code=%s AND po.docstatus=1 AND po.status NOT IN ('Closed','Completed')""",
            KOD, as_dict=True)
        print("  OPEN_PO|", [dict(x) for x in rr] or "(yok)")

    print("=" * 64)
    print("== AMB 0082 FIX DURUMU ==")
    for x in frappe.db.sql("""SELECT se.name, se.stock_entry_type sety, se.docstatus ds, se.posting_date pd,
        se.creation, sed.qty, sed.basic_rate, sed.serial_and_batch_bundle sab
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE sed.item_code='AMB 0082' AND se.name LIKE 'MAT-STE-2026-007%'
        ORDER BY se.creation DESC LIMIT 10""", as_dict=True):
        print("SE|", dict(x))
    for x in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
        WHERE item_code='AMB 0082' AND actual_qty != 0""", as_dict=True):
        print("BIN|", dict(x))
    for x in frappe.db.sql("""SELECT name, status, creation FROM `tabRepost Item Valuation`
        WHERE item_code='AMB 0082' ORDER BY creation DESC LIMIT 4""", as_dict=True):
        print("RP|", dict(x))
    print("RP_OPEN|", frappe.db.sql("""SELECT COUNT(*) FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress')""")[0][0])
    for x in frappe.db.sql("""SELECT voucher_no, account, debit, credit FROM `tabGL Entry`
        WHERE voucher_no IN ('MAT-STE-2026-00787','MAT-STE-2026-00788')
        ORDER BY voucher_no, name""", as_dict=True):
        print("GL|", dict(x))
    print("== SON YRD BATCH ADLARI (konvansiyon) ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, creation FROM `tabBatch`
        WHERE item LIKE %(p)s ORDER BY creation DESC LIMIT 12""", {"p": "YRD 0%"}, as_dict=True):
        print("  YB|", dict(r))
    print("DONE|", frappe.utils.now())