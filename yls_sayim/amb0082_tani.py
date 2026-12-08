import frappe

ITEM = "AMB 0082"


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value(
        "Item", ITEM,
        ["item_name", "stock_uom", "has_batch_no", "has_serial_no", "disabled",
         "item_group", "is_stock_item"], as_dict=True)
    print("ITEM|", it)
    if not it:
        print("!! ITEM BULUNAMADI")
        return

    print()
    print("== STOCK SETTINGS ==")
    for r in frappe.db.sql("""SELECT field, value FROM `tabSingles`
        WHERE doctype='Stock Settings'
        AND field IN ('use_serial_batch_fields','allow_negative_stock')""", as_dict=True):
        print("SS|", r.field, "=", r.value)

    print()
    print("== BIN (AMB 0082) ==")
    tq = tv = 0.0
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, ordered_qty,
        projected_qty, valuation_rate, stock_value FROM `tabBin`
        WHERE item_code=%s ORDER BY warehouse""", (ITEM,), as_dict=True):
        tq += float(r.actual_qty or 0)
        tv += float(r.stock_value or 0)
        print(f"BIN| {r.warehouse} | qty={float(r.actual_qty or 0):g}"
              f" | rezerve={float(r.reserved_qty or 0):g}"
              f" | siparis={float(r.ordered_qty or 0):g}"
              f" | proj={float(r.projected_qty or 0):g}"
              f" | rate={float(r.valuation_rate or 0):.4f}"
              f" | deger={float(r.stock_value or 0):.2f}")
    print(f"BIN_TOP| qty={tq:g} | deger={tv:.2f}")

    print()
    print("== MEVCUT BATCH KAYITLARI (AMB 0082) ==")
    rows = frappe.db.sql("""SELECT name, batch_qty, manufacturing_date, expiry_date
        FROM `tabBatch` WHERE item=%s ORDER BY name""", (ITEM,), as_dict=True)
    for r in rows:
        print("BATCH|", r.name, "| qty=", r.batch_qty, "| imal=", r.manufacturing_date, "| skt=", r.expiry_date)
    print("BATCH_N|", len(rows))

    print()
    print("== SABB (AMB 0082) ==")
    sb = frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s ORDER BY sabb.creation""", (ITEM,), as_dict=True)
    for r in sb:
        print("SABB|", r)
    print("SABB_N|", len(sb))

    print()
    print("== SON AMB PARTI ADLARI (konvansiyon) ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, creation
        FROM `tabBatch` WHERE item LIKE 'AMB%' ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("X|", r.name, "|", r.item, "| qty=", r.batch_qty, "|", r.creation)

    print()
    print("== SLE ozet (aktif) ==")
    a = frappe.db.sql("""SELECT COUNT(*) n, IFNULL(SUM(actual_qty),0) q FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0""", (ITEM,), as_dict=True)[0]
    b = frappe.db.sql("""SELECT IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND actual_qty>0""", (ITEM,))[0][0]
    c = frappe.db.sql("""SELECT IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND actual_qty<0""", (ITEM,))[0][0]
    print(f"OZET| satir={a.n} | net={float(a.q):g} | giren={float(b):g} | cikan={float(c):g}")

    print()
    print("== SLE son 12 hareket ==")
    for r in frappe.db.sql("""SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q,
        qty_after_transaction qat, warehouse, batch_no, is_cancelled
        FROM `tabStock Ledger Entry` WHERE item_code=%s
        ORDER BY posting_date DESC, creation DESC LIMIT 12""", (ITEM,), as_dict=True):
        print(f"SLE| {r.posting_date} | {r.vt} {r.vn} | q={float(r.q or 0):g}"
              f" | qat={float(r.qat or 0):g} | {r.warehouse} | parti={r.batch_no or '-'}"
              f" | iptal={r.is_cancelled}")

    print()
    print("== TASLAK BELGELER ==")
    found = 0
    for r in frappe.db.sql("""SELECT se.name, se.stock_entry_type, se.posting_date
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE d.item_code=%s AND se.docstatus=0""", (ITEM,), as_dict=True):
        found += 1
        print("DRAFT_SE|", r.name, "|", r.stock_entry_type, "|", r.posting_date)
    for r in frappe.db.sql("""SELECT pr.name, pr.posting_date FROM `tabPurchase Receipt` pr
        JOIN `tabPurchase Receipt Item` d ON d.parent=pr.name
        WHERE d.item_code=%s AND pr.docstatus=0""", (ITEM,), as_dict=True):
        found += 1
        print("DRAFT_PR|", r.name, "|", r.posting_date)
    if not found:
        print("(temiz - taslak yok)")

    print()
    print("== REFERANS: daha once parti acilan AMB'lar ==")
    for k in ("AMB 0093", "AMB 0118", "AMB 0119", "AMB 0104"):
        hb = frappe.db.get_value("Item", k, "has_batch_no")
        bins = frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
            FROM `tabBin` WHERE item_code=%s AND actual_qty != 0 ORDER BY warehouse""", (k,), as_dict=True)
        print(f"REF| {k} | has_batch_no={hb} | " +
              "; ".join(f"{x.warehouse} qty={float(x.actual_qty):g} rate={float(x.valuation_rate or 0):.4f} deger={float(x.stock_value or 0):.2f}" for x in bins))
        for x in frappe.db.sql("""SELECT name, batch_qty, manufacturing_date, expiry_date
            FROM `tabBatch` WHERE item=%s""", (k,), as_dict=True):
            print(f"REFB| {k} | {x.name} | qty={x.batch_qty} | imal={x.manufacturing_date} | skt={x.expiry_date}")

    print()
    print("== ORNEK DONUSUM SATIRLAR (STE-00741..746) ==")
    for r in frappe.db.sql("""SELECT name, stock_entry_type, posting_date, docstatus
        FROM `tabStock Entry` WHERE name BETWEEN 'MAT-STE-2026-00741' AND 'MAT-STE-2026-00746'
        ORDER BY name""", as_dict=True):
        print(f"STE| {r.name} | {r.stock_entry_type} | {r.posting_date} | ds={r.docstatus}")
    for r in frappe.db.sql("""SELECT parent, item_code, qty, basic_rate, s_warehouse, t_warehouse, batch_no
        FROM `tabStock Entry Detail` WHERE parent BETWEEN 'MAT-STE-2026-00741' AND 'MAT-STE-2026-00746'
        ORDER BY parent, idx""", as_dict=True):
        print(f"STED| {r.parent} | {r.item_code} | q={r.qty} | rate={r.basic_rate}"
              f" | {r.s_warehouse or ''} -> {r.t_warehouse or ''} | parti={r.batch_no or '-'}")

    print("DONE|", frappe.utils.now())