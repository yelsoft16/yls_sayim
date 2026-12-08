import frappe


def execute():
    print("ITEM|", frappe.db.sql(
        "SELECT name, has_batch_no, modified, modified_by FROM `tabItem` WHERE name='AMB 0074'", as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("BATCH|", frappe.db.sql(
        """SELECT name, batch_qty, manufacturing_date, creation, modified_by, reference_doctype, reference_name, disabled
           FROM `tabBatch` WHERE item='AMB 0074' ORDER BY creation""", as_dict=True))
    print("RECO|", frappe.db.sql(
        """SELECT name, docstatus, posting_date, purpose FROM `tabStock Reconciliation`
           WHERE name IN ('MAT-RECO-2026-00118','MAT-RECO-2026-00119','MAT-RECO-2026-00120','MAT-RECO-2026-00121')
           ORDER BY name""", as_dict=True))
    sle = frappe.db.sql(
        """SELECT voucher_no, actual_qty, qty_after_transaction, warehouse, batch_no
           FROM `tabStock Ledger Entry`
           WHERE voucher_no IN ('MAT-RECO-2026-00120','MAT-RECO-2026-00121')
           ORDER BY creation""", as_dict=True)
    print("SLE_SON|", sle)
    # SABB ile partiye bağlı giriş
    sab = frappe.db.sql(
        """SELECT sabb.voucher_no vn, sbe.batch_no, sbe.qty, sbe.warehouse
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code='AMB 0074' ORDER BY sabb.creation""", as_dict=True)
    print("SABB|", sab)