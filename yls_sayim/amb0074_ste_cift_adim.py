import frappe


def execute():
    DEPO = "Yardımcı Malzeme - FURISAN"

    # ADIM C1: Material Issue 620 (partisiz, has_batch=0, 0 değerli)
    ste = frappe.new_doc("Stock Entry")
    ste.stock_entry_type = "Material Issue"
    ste.purpose = "Material Issue"
    ste.company = "Furisan Gıda Sanayi"
    ste.set_posting_time = 1
    ste.posting_date = frappe.utils.today()
    ste.posting_time = frappe.utils.nowtime()[:8]
    it = ste.append("items", {})
    it.item_code = "AMB 0074"
    it.s_warehouse = DEPO
    it.qty = 620.0
    it.uom = "ADET"
    it.allow_zero_valuation_rate = 1
    try:
        ste.flags.ignore_permissions = True
        ste.insert(ignore_permissions=True)
        ste.submit()
        print("C1|", ste.name, "|docstatus=", ste.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("C1_HATA|", repr(e))
        return
    print("BIN_C1|", frappe.db.sql(
        "SELECT actual_qty FROM `tabBin` WHERE item_code='AMB 0074' AND warehouse=%s", DEPO, as_dict=True))

    # ADIM C2: has_batch=1
    frappe.db.set_value("Item", "AMB 0074", "has_batch_no", 1)
    frappe.db.commit()

    # ADIM D: Material Receipt 620 -> parti 20260430
    ste2 = frappe.new_doc("Stock Entry")
    ste2.stock_entry_type = "Material Receipt"
    ste2.purpose = "Material Receipt"
    ste2.company = "Furisan Gıda Sanayi"
    ste2.set_posting_time = 1
    ste2.posting_date = frappe.utils.today()
    ste2.posting_time = frappe.utils.nowtime()[:8]
    it2 = ste2.append("items", {})
    it2.item_code = "AMB 0074"
    it2.t_warehouse = DEPO
    it2.qty = 620.0
    it2.uom = "ADET"
    it2.allow_zero_valuation_rate = 1
    it2.batch_no = "AMB 0074-20260430"
    it2.use_serial_batch_fields = 1
    try:
        ste2.flags.ignore_permissions = True
        ste2.insert(ignore_permissions=True)
        ste2.submit()
        print("D|", ste2.name, "|docstatus=", ste2.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("D_HATA|", repr(e))
        return

    print("BIN_SON|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("KARTLAR_SON|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074' ORDER BY name", as_dict=True))
    print("ITEM_SON|", frappe.db.get_value("Item", "AMB 0074", "has_batch_no"))