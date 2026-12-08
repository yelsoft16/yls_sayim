import frappe
from frappe.utils import today, nowtime

SIRKET = "Furisan Gıda Sanayi"
ISLER = [
    {"kod": "YRD 0055", "parti": "YRD 0055-20260430"},
    {"kod": "YRD 0032", "parti": "YRD 0032-20260430"},
    {"kod": "YRD 0056", "parti": "YRD 0056-20260430"},
]


def _clear_item_cache(kod):
    try:
        frappe.clear_document_cache("Item", kod)
    except Exception:
        try:
            frappe.clear_cache(doctype="Item")
        except Exception:
            pass


def _isle(kod, parti):
    print("=" * 60)
    it = frappe.db.get_value("Item", kod,
        ["item_name", "stock_uom", "has_batch_no", "disabled", "is_stock_item"], as_dict=True)
    print("ITEM|", kod, "|", it)
    if not it:
        return (kod, "BULUNAMADI", None)
    if it.has_batch_no:
        print("DURDU| zaten partili")
        return (kod, "ZATEN_PARTILI", None)
    if it.disabled:
        print("DURDU| urun pasif")
        return (kod, "PASIF", None)

    bins = frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s AND actual_qty != 0 ORDER BY actual_qty DESC""", kod, as_dict=True)
    print("ONCE_BIN|", [dict(b) for b in bins])
    pos = [b for b in bins if float(b["actual_qty"]) > 0]
    neg = [b for b in bins if float(b["actual_qty"]) < 0]
    if neg:
        print("DURDU| negatif bakiye:", [dict(b) for b in neg])
        return (kod, "NEGATIF", None)
    if len(pos) > 1:
        print("DURDU| birden fazla pozitif depo")
        return (kod, "COKLU_DEPO", None)
    wh = pos[0]["warehouse"] if pos else None
    qty = float(pos[0]["actual_qty"]) if pos else 0.0
    rate = float(pos[0]["valuation_rate"] or 0) if pos else 0.0
    if pos and float(pos[0]["reserved_qty"] or 0):
        print("DURDU| rezerve stok:", pos[0]["reserved_qty"])
        return (kod, "REZERVE", None)
    print("QTY|", qty, "| RATE|", rate, "| DEPO|", wh)

    dr = frappe.db.sql("""SELECT DISTINCT se.name FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE d.item_code=%s AND se.docstatus=0""", kod, as_dict=True)
    if dr:
        print("DURDU| taslak fis var:", [x.name for x in dr])
        return (kod, "TASLAK", [x.name for x in dr])

    created = {}
    try:
        if qty:
            se = frappe.new_doc("Stock Entry")
            se.stock_entry_type = "Material Issue"
            se.purpose = "Material Issue"
            se.company = SIRKET
            se.set_posting_time = 1
            se.posting_date = today()
            se.posting_time = nowtime()[:8]
            r = se.append("items", {})
            r.item_code = kod
            r.s_warehouse = wh
            r.qty = qty
            r.uom = it.stock_uom
            r.allow_zero_valuation_rate = 1
            se.flags.ignore_permissions = True
            se.insert(ignore_permissions=True)
            se.submit()
            created["issue"] = se.name
            print("C1_ISSUE|", se.name)

        frappe.db.set_value("Item", kod, "has_batch_no", 1)
        _clear_item_cache(kod)
        print("C2| has_batch_no=1")

        if not frappe.db.exists("Batch", parti):
            b = frappe.new_doc("Batch")
            b.item = kod
            b.batch_id = parti
            b.flags.ignore_permissions = True
            b.insert(ignore_permissions=True)
            print("C3| PARTI|", parti)
        else:
            print("C3| PARTI_MEVCUT|", parti)

        if qty:
            se2 = frappe.new_doc("Stock Entry")
            se2.stock_entry_type = "Material Receipt"
            se2.purpose = "Material Receipt"
            se2.company = SIRKET
            se2.set_posting_time = 1
            se2.posting_date = today()
            se2.posting_time = nowtime()[:8]
            r2 = se2.append("items", {})
            r2.item_code = kod
            r2.t_warehouse = wh
            r2.qty = qty
            r2.uom = it.stock_uom
            if rate > 0:
                r2.basic_rate = rate
            else:
                r2.allow_zero_valuation_rate = 1
            r2.use_serial_batch_fields = 1
            r2.batch_no = parti
            se2.flags.ignore_permissions = True
            se2.insert(ignore_permissions=True)
            se2.submit()
            created["receipt"] = se2.name
            print("C4_RECEIPT|", se2.name, "| rate=", se2.items[0].basic_rate, "| rate2=", se2.items[0].valuation_rate,
                  "| bundle=", se2.items[0].serial_and_batch_bundle)
        else:
            print("C4| (stok yok - sadece takip+kart)")

        frappe.db.commit()
        print("COMMIT| OK")
    except Exception as e:
        frappe.db.rollback()
        print("HATA| ROLLBACK|", repr(e)[:500])
        return (kod, "HATA", repr(e)[:200])

    print("SON_HB|", frappe.db.get_value("Item", kod, "has_batch_no"))
    print("SON_BIN|", [dict(x) for x in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s AND (actual_qty != 0 OR stock_value != 0)""", kod, as_dict=True)])
    print("SON_BATCH|", [dict(x) for x in frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", kod, as_dict=True)])
    return (kod, "TAMAM", created)


def execute():
    print("NOW|", frappe.utils.now())
    ozet = []
    for is_ in ISLER:
        ozet.append(_isle(is_["kod"], is_["parti"]))
    print("=" * 60)
    print("OZET|")
    for o in ozet:
        print("  ", o)
    print("BITTI|", frappe.utils.now())