import frappe


def execute():
    print("NOW|", frappe.utils.now())
    KOD = "AMB 0005"
    DEPO = "Yardımcı Malzeme - FURISAN"
    PARTI = "AMB 0005-20260430"
    SIRKET = "Furisan Gıda Sanayi"

    hb = frappe.db.get_value("Item", KOD, "has_batch_no")
    print("ONCE| has_batch_no=", hb)
    if hb:
        print("DURDU| has_batch_no zaten 1")
        return

    binlar = frappe.db.sql(
        "SELECT warehouse, actual_qty, reserved_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0",
        KOD, as_dict=True)
    print("ONCE_BIN|", binlar)
    pos = [b for b in binlar if b["actual_qty"] > 0]
    if len(pos) != 1 or pos[0]["warehouse"] != DEPO:
        print("DURDU| beklenmeyen depo dagilimi")
        return
    qty = pos[0]["actual_qty"]
    if not qty or qty <= 0:
        print("DURDU| baglanacak stok yok")
        return
    print("QTY|", qty)

    # Rezerv kontrolu
    if pos[0]["reserved_qty"]:
        print("DURDU| rezerve stok var:", pos[0]["reserved_qty"])
        return

    # C1: partisiz stok cikisi (parti takibi henuz kapali)
    ste = frappe.new_doc("Stock Entry")
    ste.stock_entry_type = "Material Issue"
    ste.purpose = "Material Issue"
    ste.company = SIRKET
    ste.set_posting_time = 1
    ste.posting_date = frappe.utils.today()
    ste.posting_time = frappe.utils.nowtime()[:8]
    r1 = ste.append("items", {})
    r1.item_code = KOD
    r1.s_warehouse = DEPO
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

    print("ARA_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", KOD, as_dict=True))

    # C2: parti takibi
    frappe.db.set_value("Item", KOD, "has_batch_no", 1)
    frappe.db.commit()
    print("C2| has_batch_no=1")

    # C3: parti karti (varsa kullan)
    if not frappe.db.exists("Batch", PARTI):
        b = frappe.new_doc("Batch")
        b.item = KOD
        b.batch_id = PARTI
        b.flags.ignore_permissions = True
        b.insert(ignore_permissions=True)
        frappe.db.commit()
        print("PARTI_OLUSTURULDU|", PARTI)
    else:
        print("PARTI_MEVCUT|", PARTI)

    # D: partili giris
    ste2 = frappe.new_doc("Stock Entry")
    ste2.stock_entry_type = "Material Receipt"
    ste2.purpose = "Material Receipt"
    ste2.company = SIRKET
    ste2.set_posting_time = 1
    ste2.posting_date = frappe.utils.today()
    ste2.posting_time = frappe.utils.nowtime()[:8]
    r2 = ste2.append("items", {})
    r2.item_code = KOD
    r2.t_warehouse = DEPO
    r2.qty = qty
    r2.uom = "ADET"
    r2.allow_zero_valuation_rate = 1
    r2.batch_no = PARTI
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
    print("SON_ITEM| has_batch_no=", frappe.db.get_value("Item", KOD, "has_batch_no"))
    print("SON_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", KOD, as_dict=True))
    print("SON_BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", KOD, as_dict=True))
    print("SON_SABB|", frappe.db.sql(
        """SELECT sabb.voucher_no, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 3""", KOD, as_dict=True))
    b = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) t FROM `tabBin` WHERE item_code=%s", KOD)[0][0]
    bt = frappe.db.sql("SELECT COALESCE(SUM(batch_qty),0) t FROM `tabBatch` WHERE item=%s", KOD)[0][0]
    print(f"TUTARLILIK| Bin={b} | BatchQty={bt} |", "OK" if abs(b - bt) < 0.001 else "FARK!")