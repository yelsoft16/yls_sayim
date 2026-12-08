import frappe

KOD = "AMB 0082"
PARTI = "AMB 0082-20260430"
DEPO = "Yardımcı Malzeme - FURISAN"
SIRKET = "Furisan Gıda Sanayi"


def _clear_item_cache(kod):
    try:
        frappe.clear_document_cache("Item", kod)
    except Exception:
        try:
            frappe.clear_cache(doctype="Item")
        except Exception:
            pass


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value("Item", KOD, ["item_name", "stock_uom", "has_batch_no"], as_dict=True)
    print("ITEM|", it)
    if it.has_batch_no:
        print("DURDU| zaten partili")
        return

    print("MEVCUT_PARTILER|", [f"{r.name}" for r in frappe.db.sql("""SELECT name FROM `tabBatch`
        WHERE item IN ('AMB 0087','AMB 0088','AMB 0048','AMB 0002','AMB 0005','AMB 0089','AMB 0003',
                       'AMB 0104','AMB 0118','AMB 0119','AMB 0093','AMB 0074','AMB 0012')
        ORDER BY creation DESC LIMIT 30""", as_dict=True)])

    bins = frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s AND actual_qty != 0""", KOD, as_dict=True)
    print("ONCE_BIN|", bins)
    pos = [b for b in bins if float(b["actual_qty"]) > 0]
    if len(pos) != 1 or pos[0]["warehouse"] != DEPO:
        print("DURDU| beklenmeyen depo dagilimi")
        return
    if float(pos[0]["reserved_qty"] or 0):
        print("DURDU| rezerve stok var:", pos[0]["reserved_qty"])
        return
    qty = float(pos[0]["actual_qty"])
    rate = float(pos[0]["valuation_rate"] or 0)
    print("QTY|", qty, "| RATE|", rate, "| DEGER|", round(qty * rate, 2))

    if frappe.db.exists("Batch", PARTI):
        print("PARTI_ZATEN_VAR|", PARTI)

    created = {}
    try:
        # 1) partisiz cikis
        se = frappe.new_doc("Stock Entry")
        se.stock_entry_type = "Material Issue"
        se.purpose = "Material Issue"
        se.company = SIRKET
        se.set_posting_time = 1
        se.posting_date = frappe.utils.today()
        se.posting_time = frappe.utils.nowtime()[:8]
        r = se.append("items", {})
        r.item_code = KOD
        r.s_warehouse = DEPO
        r.qty = qty
        r.uom = "ADET"
        r.allow_zero_valuation_rate = 1
        se.flags.ignore_permissions = True
        se.insert(ignore_permissions=True)
        se.submit()
        created["issue"] = se.name
        print("C1_ISSUE|", se.name, "| ds=", se.docstatus)

        # 2) parti takibini ac
        frappe.db.set_value("Item", KOD, "has_batch_no", 1)
        _clear_item_cache(KOD)
        print("C2| has_batch_no=1 (cache temizlendi)")

        # 3) parti karti
        if not frappe.db.exists("Batch", PARTI):
            b = frappe.new_doc("Batch")
            b.item = KOD
            b.batch_id = PARTI
            b.flags.ignore_permissions = True
            b.insert(ignore_permissions=True)
            print("C3| PARTI_OLUSTURULDU|", PARTI)
        else:
            print("C3| PARTI_MEVCUT|", PARTI)

        # 4) partili giris (ayni miktar + ayni deger)
        se2 = frappe.new_doc("Stock Entry")
        se2.stock_entry_type = "Material Receipt"
        se2.purpose = "Material Receipt"
        se2.company = SIRKET
        se2.set_posting_time = 1
        se2.posting_date = frappe.utils.today()
        se2.posting_time = frappe.utils.nowtime()[:8]
        r2 = se2.append("items", {})
        r2.item_code = KOD
        r2.t_warehouse = DEPO
        r2.qty = qty
        r2.uom = "ADET"
        r2.basic_rate = rate
        r2.allow_zero_valuation_rate = 1
        r2.use_serial_batch_fields = 1
        r2.batch_no = PARTI
        se2.flags.ignore_permissions = True
        se2.insert(ignore_permissions=True)
        se2.submit()
        created["receipt"] = se2.name
        print("C4_RECEIPT|", se2.name, "| ds=", se2.docstatus)

        frappe.db.commit()
        print("COMMIT| OK")
    except Exception as e:
        frappe.db.rollback()
        print("HATA| ROLLBACK YAPILDI|", repr(e)[:600])
        return

    print()
    print("SON_HB|", frappe.db.get_value("Item", KOD, "has_batch_no"))
    print("SON_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s""", KOD, as_dict=True))
    print("SON_BATCH|", frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", KOD, as_dict=True))
    print("SON_SABB|", frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s ORDER BY sabb.creation""", KOD, as_dict=True))
    for vn in created.values():
        print("YENI_FIS_SLE|", vn, "|", frappe.db.sql("""SELECT posting_date, actual_qty, qty_after_transaction, batch_no
            FROM `tabStock Ledger Entry` WHERE voucher_no=%s ORDER BY creation""", vn, as_dict=True))
    print("BITTI|", frappe.utils.now())