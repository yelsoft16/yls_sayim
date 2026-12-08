import frappe


def execute():
    # Ön kontrol: Hammadde deposu 90 kg, batch'siz stok
    bin = frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='HMÇ 0001' AND warehouse='Hammadde - FURISAN'""",
        as_dict=True,
    )
    print("BIN_ONCE|", bin)

    reco = frappe.new_doc("Stock Reconciliation")
    reco.company = "Furisan Gıda Sanayi"
    reco.set_posting_time = 1
    reco.posting_date = frappe.utils.today()
    reco.posting_time = frappe.utils.nowtime()[:8]
    reco.purpose = "Stock Reconciliation"

    item = reco.append("items", {})
    item.item_code = "HMÇ 0001"
    item.warehouse = "Hammadde - FURISAN"
    item.qty = 0  # 90 -> 0

    try:
        reco.flags.ignore_permissions = True
        reco.flags.ignore_mandatory = True
        reco.insert(ignore_permissions=True)
        print("RECO_INSERT|", reco.name, "|docstatus=", reco.docstatus)
        try:
            reco.submit()
            print("RECO_SUBMIT|", reco.name, "|docstatus=", reco.docstatus)
            print("SATIR|", reco.items[0].item_code, "|qty=", reco.items[0].qty,
                  "|rate=", reco.items[0].valuation_rate, "|diff=", reco.items[0].stock_value_difference)
        except Exception as e:
            frappe.db.rollback()
            print("RECO_SUBMIT_HATA|", repr(e))
    except Exception as e:
        frappe.db.rollback()
        print("RECO_INSERT_HATA|", repr(e))