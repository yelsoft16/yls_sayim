import frappe


def execute():
    # C) 20260430 için partisiz sayım: hedef 1941 (2561'den sadece partisiz 620 düşer; 1941 zaten 2026/8 kartında)
    frappe.db.set_value("Item", "AMB 0074", "has_batch_no", 0)
    frappe.db.commit()

    reco = frappe.new_doc("Stock Reconciliation")
    reco.company = "Furisan Gıda Sanayi"
    reco.set_posting_time = 1
    reco.posting_date = frappe.utils.today()
    reco.posting_time = frappe.utils.nowtime()[:8]
    reco.purpose = "Stock Reconciliation"
    item = reco.append("items", {})
    item.item_code = "AMB 0074"
    item.warehouse = "Yardımcı Malzeme - FURISAN"
    item.qty = 1941.0
    item.valuation_rate = 0.0
    try:
        reco.flags.ignore_permissions = True
        reco.insert(ignore_permissions=True)
        reco.submit()
        print("C| RECO_SUBMIT", reco.name, "|docstatus=", reco.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("C_HATA|", repr(e))
        return
    frappe.db.commit()
    print("C_BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))

    # D) has_batch tekrar aç ve 620'yi batch'e geri koy
    frappe.db.set_value("Item", "AMB 0074", "has_batch_no", 1)

    reco2 = frappe.new_doc("Stock Reconciliation")
    reco2.company = "Furisan Gıda Sanayi"
    reco2.set_posting_time = 1
    reco2.posting_date = frappe.utils.today()
    reco2.posting_time = frappe.utils.nowtime()[:8]
    reco2.purpose = "Stock Reconciliation"
    item2 = reco2.append("items", {})
    item2.item_code = "AMB 0074"
    item2.warehouse = "Yardımcı Malzeme - FURISAN"
    item2.qty = 620.0
    item2.batch_no = "AMB 0074-20260430"
    item2.use_serial_batch_fields = 1
    try:
        reco2.flags.ignore_permissions = True
        reco2.insert(ignore_permissions=True)
        reco2.submit()
        print("D| RECO_SUBMIT", reco2.name, "|docstatus=", reco2.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("D_HATA|", repr(e))
        return

    print("BIN_SON|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("KARTLAR_SON|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074' ORDER BY name", as_dict=True))