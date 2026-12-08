import frappe

DEPO = "Yardımcı Malzeme - FURISAN"
SIRKET = "Furisan Gıda Sanayi"
ISLER = [
    {"kod": "AMB 0104", "parti": "AMB 0104-20260430"},
    {"kod": "AMB 0118", "parti": "AMB 0118-20260430"},
    {"kod": "AMB 0119", "parti": "AMB 0119-20260430"},
    {"kod": "AMB 0093", "parti": "AMB 0093-20260430"},
]


def _ste(tip, kod, qty, parti=None):
    try:
        ste = frappe.new_doc("Stock Entry")
        ste.stock_entry_type = tip
        ste.purpose = tip
        ste.company = SIRKET
        ste.set_posting_time = 1
        ste.posting_date = frappe.utils.today()
        ste.posting_time = frappe.utils.nowtime()[:8]
        r = ste.append("items", {})
        r.item_code = kod
        if tip == "Material Issue":
            r.s_warehouse = DEPO
        else:
            r.t_warehouse = DEPO
        r.qty = qty
        r.uom = "ADET"
        r.allow_zero_valuation_rate = 1
        if parti:
            r.batch_no = parti
            r.use_serial_batch_fields = 1
        ste.flags.ignore_permissions = True
        ste.insert(ignore_permissions=True)
        ste.submit()
        frappe.db.commit()
        return ste.name
    except Exception as e:
        frappe.db.rollback()
        print("STE_HATA|", tip, "|", repr(e)[:300])
        return None


def _isle(kod, parti, ozet):
    hb = frappe.db.get_value("Item", kod, "has_batch_no")
    print("ONCE_HB|", hb)
    if hb:
        print("DURDU| zaten partili")
        ozet.append((kod, "ZATEN_PARTILI", None))
        return

    bins = frappe.db.sql(
        """SELECT warehouse, actual_qty, reserved_qty FROM `tabBin`
           WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True)
    print("ONCE_BIN|", bins)
    pos = [b for b in bins if b["actual_qty"] > 0]
    qty = None
    if pos:
        if len(pos) != 1 or pos[0]["warehouse"] != DEPO:
            print("DURDU| beklenmeyen depo dagilimi")
            ozet.append((kod, "DEPO_SORUN", bins))
            return
        if pos[0]["reserved_qty"]:
            print("DURDU| rezerve stok var:", pos[0]["reserved_qty"])
            ozet.append((kod, "REZERVE", pos[0]["reserved_qty"]))
            return
        qty = pos[0]["actual_qty"]
    print("QTY|", qty)

    f1 = None
    if qty:
        f1 = _ste("Material Issue", kod, qty)
        if not f1:
            ozet.append((kod, "ISSUE_HATA", None))
            return
        print("C1_ISSUE|", f1)

    frappe.db.set_value("Item", kod, "has_batch_no", 1)
    frappe.db.commit()
    print("C2| has_batch_no=1")

    if not frappe.db.exists("Batch", parti):
        b = frappe.new_doc("Batch")
        b.item = kod
        b.batch_id = parti
        b.flags.ignore_permissions = True
        b.insert(ignore_permissions=True)
        frappe.db.commit()
        print("PARTI_OLUSTURULDU|", parti)
    else:
        print("PARTI_MEVCUT|", parti)

    f2 = None
    if qty:
        f2 = _ste("Material Receipt", kod, qty, parti)
        if not f2:
            ozet.append((kod, "RECEIPT_HATA", {"issue": f1}))
            return
        print("D_RECEIPT|", f2)
    else:
        print("D_RECEIPT| (stok yok - atlandi)")

    print("SON_HB|", frappe.db.get_value("Item", kod, "has_batch_no"))
    print("SON_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0",
        kod, as_dict=True))
    print("SON_BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", kod, as_dict=True))
    ozet.append((kod, "TAMAM", {"issue": f1, "receipt": f2, "qty": qty}))


def execute():
    print("NOW|", frappe.utils.now())
    ozet = []
    for is_ in ISLER:
        kod, parti = is_["kod"], is_["parti"]
        print()
        print("=" * 55)
        print("URUN|", kod, "| HEDEF_PARTI|", parti)
        _isle(kod, parti, ozet)
    print()
    print("=" * 55)
    print("OZET|")
    for o in ozet:
        print("  ", o)
    print("BITTI|", frappe.utils.now())