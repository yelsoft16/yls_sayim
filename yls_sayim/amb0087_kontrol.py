import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) TASLAK MAT-RECO-2026-00128 ==")
    h = frappe.db.sql(
        """SELECT name, docstatus, owner, creation, modified, modified_by, posting_date,
                  company, cost_center, set_warehouse, expense_account
           FROM `tabStock Reconciliation` WHERE name='MAT-RECO-2026-00128'""", as_dict=True)
    print("HDR|", h)
    if h:
        full = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00128")
        print("TAM|docstatus=", full.docstatus, "|owner=", full.owner,
              "|items=", len(full.items), "|cost_center=", full.cost_center, "|expense_account=", full.expense_account)
    for r in frappe.db.sql(
            """SELECT idx, item_code, warehouse, qty, current_qty, current_valuation_rate,
                      valuation_rate, batch_no, use_serial_batch_fields, allow_zero_valuation_rate,
                      serial_and_batch_bundle
               FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00128' ORDER BY idx""",
            as_dict=True):
        print("  IT|", r)

    print()
    print("== 2) RECO-00007 / 00070 SATIRLARI (AMB 0087) ==")
    for r in frappe.db.sql(
            """SELECT parent, idx, item_code, warehouse, qty, current_qty, valuation_rate,
                      current_valuation_rate, batch_no, use_serial_batch_fields
               FROM `tabStock Reconciliation Item`
               WHERE item_code='AMB 0087' AND parent IN ('MAT-RECO-2026-00007','MAT-RECO-2026-00070')
               ORDER BY parent, idx""", as_dict=True):
        print("  ", r)

    print()
    print("== 3) SLE RAW (RECO satırları) ==")
    for r in frappe.db.sql(
            """SELECT name, voucher_no, actual_qty, qty_after_transaction, incoming_rate, valuation_rate,
                      stock_value, stock_value_difference, docstatus, is_cancelled
               FROM `tabStock Ledger Entry` WHERE item_code='AMB 0087'
                 AND voucher_no IN ('MAT-RECO-2026-00007','MAT-RECO-2026-00070')
               ORDER BY creation""", as_dict=True):
        print("  ", r)

    print()
    print("== 4) AMB 0087 SON HAREKETLER/YORUMLAR ==")
    for r in frappe.db.sql(
            """SELECT creation, owner, reference_doctype, reference_name, LEFT(content,150) c
               FROM `tabComment` WHERE reference_doctype='Item' AND reference_name='AMB 0087'
               ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print("  CM|", r)
    for r in frappe.db.sql(
            """SELECT name, creation, owner FROM `tabVersion`
               WHERE ref_doctype='Item' AND docname='AMB 0087' ORDER BY creation DESC LIMIT 5""",
            as_dict=True):
        print("  VER|", r)

    print()
    print("== 5) DİĞER TASLAKLAR (AMB 0087 içeren) ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Delivery Note", "Delivery Note Item"),
                      ("Purchase Receipt", "Purchase Receipt Item"), ("Material Request", "Material Request Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.owner, p.creation FROM `tab{child}` c
                JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='AMB 0087' AND p.docstatus=0""", as_dict=True)
        if rows:
            print(f"  {dt}|", rows)
    print("  (yukarida yoksa taslak yok)")

    print()
    print("== 6) AÇIK SİPARİŞ / REZERVASYON ==")
    for dt, child in [("Purchase Order", "Purchase Order Item"), ("Sales Order", "Sales Order Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.status FROM `{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='AMB 0087' AND p.docstatus=1 AND p.status NOT IN ('Closed','Completed','Cancelled')""",
            as_dict=True)
        print(f"  {dt}|", [f"{r['name']}/{r['status']}" for r in rows])
    try:
        rows = frappe.db.sql(
            "SELECT name, docstatus, qty FROM `tabStock Reservation Entry` WHERE item_code='AMB 0087'",
            as_dict=True)
        print("  SRE|", rows)
    except Exception as e:
        print("  SRE| ERR", repr(e)[:80])

    print()
    print("== 7) MEVCUT PARTİ KARTI ==")
    print("  BATCH|", frappe.db.sql(
        """SELECT name, item, batch_qty, manufacturing_date, expiry_date, disabled
           FROM `tabBatch` WHERE item='AMB 0087'""", as_dict=True))