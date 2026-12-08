import frappe


def execute():
    # 1.941 adedi AMB 0074-2026/8 partisine geri ekle (Bin 620 -> 2561)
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
    item.batch_no = "AMB 0074-2026/8"
    item.use_serial_batch_fields = 1

    try:
        reco.flags.ignore_permissions = True
        reco.insert(ignore_permissions=True)
        print("RECO_INSERT|", reco.name)
        reco.submit()
        print("RECO_SUBMIT|", reco.name, "|docstatus=", reco.docstatus)
    except Exception as e:
        frappe.db.rollback()
        print("RECO_HATA|", repr(e))
        return

    print("BIN_SON|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("BATCH_SON|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074' ORDER BY name", as_dict=True))
    sle = frappe.db.sql(
        """SELECT voucher_no, item_code, actual_qty, qty_after_transaction, warehouse
           FROM `tabStock Ledger Entry` WHERE voucher_no=%s ORDER BY creation""",
        reco.name, as_dict=True)
    print("SLE|", sle)