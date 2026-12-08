import frappe

URUNLER = [
    {"kod": "AMB 0087", "depo": "Yardımcı Malzeme - FURISAN", "parti": "AMB 0087-20260430"},
    {"kod": "AMB 0088", "depo": "Yardımcı Malzeme - FURISAN", "parti": "AMB 0088-20260430"},
    {"kod": "AMB 0048", "depo": "Yardımcı Malzeme - FURISAN", "parti": "AMB 0048-20260430"},
]
SIRKET = "Furisan Gıda Sanayi"


def _isle(u):
    kod, depo, parti = u["kod"], u["depo"], u["parti"]
    print()
    print("==========", kod, "==========")

    hb = frappe.db.get_value("Item", kod, "has_batch_no")
    print("ONCE| has_batch_no=", hb)
    if hb:
        print("DURDU| zaten partili")
        return
    binlar = frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", kod, as_dict=True)
    print("BIN|", binlar)
    pos = [b for b in binlar if b["actual_qty"] > 0]
    if len(pos) != 1 or pos[0]["warehouse"] != depo:
        print("DURDU| beklenmeyen depo dagilimi")
        return
    qty = pos[0]["actual_qty"]
    if not qty or qty <= 0:
        print("DURDU| baglanacak stok yok")
        return
    print("QTY|", qty)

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

    # C1: partisiz stok cikisi
    ste = frappe.new_doc("Stock Entry")
    ste.stock_entry_type = "Material Issue"
    ste.purpose = "Material Issue"
    ste.company = SIRKET
    ste.set_posting_time = 1
    ste.posting_date = frappe.utils.today()
    ste.posting_time = frappe.utils.nowtime()[:8]
    r1 = ste.append("items", {})
    r1.item_code = kod
    r1.s_warehouse = depo
    r1.qty = qty
    r1.uom = "ADET"
    r1.allow_zero_valuation_rate = 1
    try:
        ste.flags.ignore_permissions = True
        ste.insert(ignore_permissions=True)
        ste.submit()
        frappe.db.commit()
        print("C1_ISSUE|", ste.name, "|ds=", ste.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("C1_HATA|", repr(e)[:300])
        return

    # C2: parti takibi
    frappe.db.set_value("Item", kod, "has_batch_no", 1)
    frappe.db.commit()
    print("C2| has_batch_no=1")

    # D: partili giris
    ste2 = frappe.new_doc("Stock Entry")
    ste2.stock_entry_type = "Material Receipt"
    ste2.purpose = "Material Receipt"
    ste2.company = SIRKET
    ste2.set_posting_time = 1
    ste2.posting_date = frappe.utils.today()
    ste2.posting_time = frappe.utils.nowtime()[:8]
    r2 = ste2.append("items", {})
    r2.item_code = kod
    r2.t_warehouse = depo
    r2.qty = qty
    r2.uom = "ADET"
    r2.allow_zero_valuation_rate = 1
    r2.batch_no = parti
    r2.use_serial_batch_fields = 1
    try:
        ste2.flags.ignore_permissions = True
        ste2.insert(ignore_permissions=True)
        ste2.submit()
        frappe.db.commit()
        print("D_RECEIPT|", ste2.name, "|ds=", ste2.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("D_HATA|", repr(e)[:300])
        return

    # Dogrulama
    print("SON_ITEM| has_batch_no=", frappe.db.get_value("Item", kod, "has_batch_no"))
    print("SON_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", kod, as_dict=True))
    print("SON_BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", kod, as_dict=True))
    print("SON_SABB|", frappe.db.sql(
        """SELECT sabb.voucher_no, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 3""", kod, as_dict=True))


def execute():
    print("NOW|", frappe.utils.now())
    for u in URUNLER:
        try:
            _isle(u)
        except Exception as e:
            frappe.db.rollback()
            print("HATA|", u["kod"], "|", repr(e)[:300])
    print()
    print("BITTI|", frappe.utils.now())