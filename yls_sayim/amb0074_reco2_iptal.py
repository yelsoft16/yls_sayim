import frappe


def execute():
    reco = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00119")
    try:
        reco.flags.ignore_permissions = True
        reco.cancel()
        print("RECO_IPTAL| MAT-RECO-2026-00119")
    except Exception as e:
        print("IPTAL_HATA|", repr(e))
        return
    frappe.db.commit()
    print("BIN|", frappe.db.sql(
        "SELECT actual_qty FROM `tabBin` WHERE item_code='AMB 0074' AND warehouse='Yardımcı Malzeme - FURISAN'", as_dict=True))
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074'", as_dict=True))