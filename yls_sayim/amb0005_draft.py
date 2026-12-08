import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) TASLAK MAT-RECO-2026-00133 HEADER ==")
    h = frappe.db.sql(
        """SELECT name, docstatus, owner, creation, modified, modified_by, posting_date,
                  company, cost_center, expense_account, set_warehouse
           FROM `tabStock Reconciliation` WHERE name='MAT-RECO-2026-00133'""", as_dict=True)
    print("HDR|", h)

    print("== 2) TÜM SATIRLAR ==")
    for r in frappe.db.sql(
            """SELECT idx, item_code, warehouse, qty, current_qty, current_valuation_rate,
                      valuation_rate, batch_no, serial_and_batch_bundle, use_serial_batch_fields,
                      allow_zero_valuation_rate
               FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00133' ORDER BY idx""",
            as_dict=True):
        print("  IT|", r)

    print("== 3) TASLAK SONRASI DEĞİŞİKLİK VAR MI (11:51 sonrası SLE) ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, qty_after_transaction, creation
               FROM `tabStock Ledger Entry` WHERE item_code='AMB 0005'
               ORDER BY creation DESC LIMIT 5""", as_dict=True):
        print("  ", r)

    print("== 4) GÜNCEL BIN ==")
    print("  ", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0005' AND actual_qty != 0",
        as_dict=True))

    print("== 5) DİĞER AÇIK TASLAKLAR (AMB 0005) ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Delivery Note", "Delivery Note Item"), ("Material Request", "Material Request Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.owner, p.creation FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='AMB 0005' AND p.docstatus=0""", as_dict=True)
        for r in rows:
            print("  ", dt, "|", r)
    print("  (yukarida yoksa sadece RECO-00133 var)")