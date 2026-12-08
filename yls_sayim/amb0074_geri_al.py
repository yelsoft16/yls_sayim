import frappe


def execute():
    # A) 00121 iptal: 20260430'deki 620'yi geri al (Bin 620 -> 0)
    try:
        r = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00121")
        r.flags.ignore_permissions = True
        r.cancel()
        print("A| 00121 iptal OK")
    except Exception as e:
        print("A_HATA|", repr(e))
        return
    frappe.db.commit()

    # B) 00120 iptal: qty=0 sayımını geri al (Bin 0 -> 2561, parti kartlarına dokunmaz)
    try:
        r = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00120")
        r.flags.ignore_permissions = True
        r.cancel()
        print("B| 00120 iptal OK")
    except Exception as e:
        print("B_HATA|", repr(e))
        return
    frappe.db.commit()

    print("BIN_SONRA_IPTAL|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("KARTLAR|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074' ORDER BY name", as_dict=True))