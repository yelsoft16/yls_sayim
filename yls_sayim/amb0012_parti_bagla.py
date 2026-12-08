import frappe


def execute():
    KOD = "AMB 0012"
    DEPO = "Yardımcı Malzeme - FURISAN"
    PARTI = "AMB 0012-20260430"

    # --- Ön kontroller ---
    hb = frappe.db.get_value("Item", KOD, "has_batch_no")
    print("ONCE_ITEM| has_batch_no=", hb)
    if hb:
        print("DURDU| has_batch_no zaten 1")
        return

    binlar = frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty > 0",
        KOD, as_dict=True)
    print("ONCE_BIN|", binlar)
    if len(binlar) != 1 or binlar[0]["warehouse"] != DEPO:
        print("DURDU| beklenmeyen depo dagilimi")
        return
    qty = binlar[0]["actual_qty"]
    if not qty or qty <= 0:
        print("DURDU| baglanacak stok yok")
        return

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

    # --- C1: partisiz stogu cikis yap (has_batch=0 durumunda) ---
    ste = frappe.new_doc("Stock Entry")
    ste.stock_entry_type = "Material Issue"
    ste.purpose = "Material Issue"
    ste.company = "Furisan Gıda Sanayi"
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
        print("C1|", ste.name, "|docstatus=", ste.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("C1_HATA|", repr(e))
        return

    print("ARA_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0",
        KOD, as_dict=True))

    # --- C2: parti takibini ac ---
    frappe.db.set_value("Item", KOD, "has_batch_no", 1)
    frappe.db.commit()
    print("C2| has_batch_no=1")

    # --- D: stogu partili geri al ---
    ste2 = frappe.new_doc("Stock Entry")
    ste2.stock_entry_type = "Material Receipt"
    ste2.purpose = "Material Receipt"
    ste2.company = "Furisan Gıda Sanayi"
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
        print("D|", ste2.name, "|docstatus=", ste2.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("D_HATA|", repr(e))
        return

    # --- Dogrulama ---
    print("SON_ITEM| has_batch_no=", frappe.db.get_value("Item", KOD, "has_batch_no"))
    print("SON_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0",
        KOD, as_dict=True))
    print("SON_BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", KOD, as_dict=True))
    print("SON_SABB|", frappe.db.sql(
        """SELECT sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 5""", KOD, as_dict=True))
    print("SON_SLE|", frappe.db.sql(
        """SELECT voucher_no, actual_qty, qty_after_transaction
           FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
           ORDER BY creation DESC LIMIT 4""", KOD, as_dict=True))