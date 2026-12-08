import frappe

ISLER = [
    {"kod": "AMB 0091", "parti": "AMB 0091-20260430"},
    {"kod": "AMB 0117", "parti": "AMB 0117-20260430"},
]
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


def _tek(kod, parti):
    print("=" * 22, kod, "=" * 22)
    it = frappe.db.get_value("Item", kod,
        ["item_name", "stock_uom", "has_batch_no", "has_serial_no", "disabled", "is_stock_item"], as_dict=True)
    print("ITEM|", dict(it) if it else it)
    if not it or not it.is_stock_item:
        print("DURDU| stok kalemi degil")
        return
    if it.has_batch_no:
        print("DURDU| has_batch_no zaten 1")
        return

    if frappe.db.exists("Batch", parti):
        bd = frappe.db.get_value("Batch", parti, ["disabled", "batch_qty", "use_batchwise_valuation"], as_dict=True)
        print("PARTI_MEVCUT|", parti, "|", dict(bd))
        if bd.disabled:
            print("DURDU| mevcut parti karti disabled")
            return
    else:
        print("PARTI_YOK|", parti, "| (giris asamasinda olusturulacak)")

    binlar = frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True)
    print("ONCE_BIN|", binlar)
    pos = [b for b in binlar if float(b["actual_qty"]) > 0]
    if len(pos) != 1 or pos[0]["warehouse"] != DEPO:
        print("DURDU| beklenmeyen depo dagilimi")
        return
    if float(pos[0]["reserved_qty"] or 0):
        print("DURDU| rezerve stok var:", pos[0]["reserved_qty"])
        return
    qty = float(pos[0]["actual_qty"])
    rate = float(pos[0]["valuation_rate"] or 0)
    print("QTY|", qty, "| RATE|", rate, "| DEGER|", round(qty * rate, 2))

    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                     ("Purchase Receipt", "tabPurchase Receipt Item"),
                     ("Sales Invoice", "tabSales Invoice Item"),
                     ("Stock Reconciliation", "tabStock Reconciliation Item")):
        rr = frappe.db.sql(f"""SELECT DISTINCT p.name FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
            WHERE d.item_code=%s AND p.docstatus=0 LIMIT 5""", kod, as_dict=True)
        if rr:
            print("DURDU| taslak var:", tbl, [x.name for x in rr])
            return
    print("TASLAK| yok")

    # A) partisiz cikis
    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = "Material Issue"
    se.purpose = "Material Issue"
    se.company = SIRKET
    se.set_posting_time = 1
    se.posting_date = frappe.utils.today()
    se.posting_time = frappe.utils.nowtime()[:8]
    r = se.append("items", {})
    r.item_code = kod
    r.s_warehouse = DEPO
    r.qty = qty
    r.uom = "ADET"
    r.allow_zero_valuation_rate = 1
    se.flags.ignore_permissions = True
    se.insert(ignore_permissions=True)
    se.submit()
    frappe.db.commit()
    print("A_ISSUE|", se.name, "| ds=", se.docstatus)
    print("ARA_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", kod, as_dict=True))

    # B) parti takibini ac
    frappe.db.set_value("Item", kod, "has_batch_no", 1)
    frappe.db.commit()
    _clear_item_cache(kod)
    print("B| has_batch_no=1 (cache temizlendi)")

    # C) parti karti (yoksa olustur)
    if not frappe.db.exists("Batch", parti):
        b = frappe.new_doc("Batch")
        b.item = kod
        b.batch_id = parti
        b.flags.ignore_permissions = True
        b.insert(ignore_permissions=True)
        frappe.db.commit()
        print("C| PARTI_OLUSTURULDU|", parti)
    else:
        print("C| PARTI_MEVCUT|", parti)

    # D) partili giris
    se2 = frappe.new_doc("Stock Entry")
    se2.stock_entry_type = "Material Receipt"
    se2.purpose = "Material Receipt"
    se2.company = SIRKET
    se2.set_posting_time = 1
    se2.posting_date = frappe.utils.today()
    se2.posting_time = frappe.utils.nowtime()[:8]
    r2 = se2.append("items", {})
    r2.item_code = kod
    r2.t_warehouse = DEPO
    r2.qty = qty
    r2.uom = "ADET"
    r2.allow_zero_valuation_rate = 1
    r2.batch_no = parti
    r2.use_serial_batch_fields = 1
    se2.flags.ignore_permissions = True
    se2.insert(ignore_permissions=True)
    se2.submit()
    frappe.db.commit()
    print("D_RECEIPT|", se2.name, "| ds=", se2.docstatus)

    # E) dogrulama
    print("SON_HB|", frappe.db.get_value("Item", kod, "has_batch_no"))
    print("SON_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s", kod, as_dict=True))
    print("SON_BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", kod, as_dict=True))
    print("SON_SABB|", frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 2""", kod, as_dict=True))
    print("YENI_SLE|", frappe.db.sql("""SELECT voucher_no, actual_qty, qty_after_transaction
        FROM `tabStock Ledger Entry` WHERE voucher_no IN (%s, %s) ORDER BY creation""",
        (se.name, se2.name), as_dict=True))


def execute():
    print("NOW|", frappe.utils.now())
    for isl in ISLER:
        try:
            _tek(isl["kod"], isl["parti"])
        except Exception as e:
            frappe.db.rollback()
            print("HATA|", isl["kod"], "| ROLLBACK|", repr(e)[:500])
    print()
    print("== GENEL OZET ==")
    for isl in ISLER:
        hb = frappe.db.get_value("Item", isl["kod"], "has_batch_no")
        b = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) FROM `tabBin` WHERE item_code=%s", isl["kod"])[0][0]
        bt = frappe.db.sql("SELECT COALESCE(SUM(batch_qty),0) FROM `tabBatch` WHERE item=%s", isl["kod"])[0][0]
        ok = bool(hb) and abs(float(b) - float(bt)) < 0.001
        print(f"OZET| {isl['kod']} | hb={hb} | Bin={b} | BatchQty={bt} |", "OK" if ok else "KONTROL ET!")
    print("QUEUE_GENEL|", frappe.db.sql(
        "SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("BITTI|", frappe.utils.now())