import frappe

SIRKET = "Furisan Gıda Sanayi"
DEPO = "Yardımcı Malzeme - FURISAN"
KOD = "AMB 0082"
PARTI = "AMB 0082-20260430"
ESKI = "MAT-STE-2026-00788"
RATE = 17.867492315
QTY = 2147.0


def execute():
    print("NOW|", frappe.utils.now())
    d = frappe.get_doc("Stock Entry", ESKI)
    print("ESKI|", d.name, "| ds=", d.docstatus, "| sety=", d.stock_entry_type,
          "| qty=", d.items[0].qty, "| rate=", d.items[0].basic_rate,
          "| bundle=", d.items[0].serial_and_batch_bundle)
    if d.docstatus != 1:
        print("DURDU| eski fis submit halinde degil")
        return
    if d.stock_entry_type != "Material Receipt":
        print("DURDU| beklenmeyen fis tipi")
        return

    yeni = None
    try:
        d.flags.ignore_permissions = True
        d.cancel()
        print("1_IPTAL|", ESKI, "| ds=", frappe.db.get_value("Stock Entry", ESKI, "docstatus"))

        se = frappe.new_doc("Stock Entry")
        se.stock_entry_type = "Material Receipt"
        se.purpose = "Material Receipt"
        se.company = SIRKET
        se.set_posting_time = 1
        se.posting_date = frappe.utils.today()
        se.posting_time = frappe.utils.nowtime()[:8]
        r = se.append("items", {})
        r.item_code = KOD
        r.t_warehouse = DEPO
        r.qty = QTY
        r.uom = "ADET"
        r.basic_rate = RATE
        r.use_serial_batch_fields = 1
        r.batch_no = PARTI
        se.flags.ignore_permissions = True
        se.insert(ignore_permissions=True)
        se.submit()
        yeni = se.name
        print("2_YENI_RECEIPT|", yeni, "| ds=", se.docstatus,
              "| rate=", se.items[0].basic_rate, "| bundle=", se.items[0].serial_and_batch_bundle)

        frappe.db.commit()
        print("COMMIT| OK")
    except Exception as e:
        frappe.db.rollback()
        print("HATA| ROLLBACK YAPILDI|", repr(e)[:800])
        return

    print()
    print("== DOGRULAMA ==")
    print("HB|", frappe.db.get_value("Item", KOD, "has_batch_no"))
    for x in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s AND actual_qty != 0""", KOD, as_dict=True):
        print("BIN|", dict(x))
    for x in frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", KOD, as_dict=True):
        print("BATCH|", dict(x))
    for x in frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sabb.docstatus, sabb.is_cancelled,
        sbe.batch_no, sbe.qty FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s ORDER BY sabb.creation""", KOD, as_dict=True):
        print("SABB|", dict(x))
    print("== GL ==")
    for x in frappe.db.sql("""SELECT voucher_no, account, debit, credit FROM `tabGL Entry`
        WHERE voucher_no IN %(v)s ORDER BY creation""",
            {"v": ["MAT-STE-2026-00787", yeni]}, as_dict=True):
        print("GL|", dict(x))
    print("== YENI SLE ==")
    for x in frappe.db.sql("""SELECT name, posting_date, actual_qty, incoming_rate, valuation_rate,
        stock_value, stock_value_difference, qty_after_transaction FROM `tabStock Ledger Entry`
        WHERE voucher_no=%s ORDER BY creation""", yeni, as_dict=True):
        print("SLE|", dict(x))
    op = frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0]
    print("REPOST_OPEN|", op)
    for x in frappe.db.sql("""SELECT name, status FROM `tabRepost Item Valuation` WHERE item_code=%s
        ORDER BY creation DESC LIMIT 3""", KOD, as_dict=True):
        print("RP|", dict(x))
    print("BITTI|", frappe.utils.now())