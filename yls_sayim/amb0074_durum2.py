import frappe


def execute():
    # Durum kontrolü: reco kalıcı mı, parti kartı ne durumda
    reco = frappe.db.sql("SELECT name, docstatus FROM `tabStock Reconciliation` WHERE name='MAT-RECO-2026-00118'", as_dict=True)
    print("RECO_DURUM|", reco)
    b = frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074'", as_dict=True)
    print("BATCH_DURUM|", b)
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))