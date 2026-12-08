import frappe


def execute():
    print("### PI ↔ PR BAĞLANTISI")
    for r in frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pii.rate, IFNULL(pii.purchase_receipt,'-') pr, IFNULL(pii.pr_detail,'-') prd
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code='YHM 0001' AND pi.docstatus=1 ORDER BY pi.posting_date DESC
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "| rate:", r["rate"], "| PR:", r["pr"], "| pr_detail:", r["prd"][:20])

    print()
    print("### RECONCILIATION (YHM 0001)")
    rows = frappe.db.sql(
        """
        SELECT sr.name, sr.posting_date, sri.qty, sri.current_qty, sri.valuation_rate, sri.current_valuation_rate
        FROM `tabStock Reconciliation Item` sri JOIN `tabStock Reconciliation` sr ON sr.name=sri.parent
        WHERE sri.item_code='YHM 0001' AND sr.docstatus=1 ORDER BY sr.posting_date
        """, as_dict=True)
    print("| kayıt:", len(rows))
    for r in rows:
        print("|", r)

    print()
    print("### 21.10.2026 PR DETAYI")
    for r in frappe.db.sql(
        "SELECT name, posting_date, supplier_name, docstatus, status FROM `tabPurchase Receipt` WHERE name='MAT-PRE-2026-00225'", as_dict=True):
        print("|", r)
    for r in frappe.db.sql(
        "SELECT item_code, qty, uom, rate, base_rate, amount, base_amount, valuation_rate FROM `tabPurchase Receipt Item` WHERE parent='MAT-PRE-2026-00225'", as_dict=True):
        print("| SATIR |", r)

    print()
    print("### 28.09.2026 PI DETAYI")
    for r in frappe.db.sql(
        "SELECT name, posting_date, supplier_name, docstatus, net_total, grand_total, status, IFNULL(bill_no,'-') bill_no FROM `tabPurchase Invoice` WHERE name='ACC-PINV-2026-00930'", as_dict=True):
        print("|", r)
    return {}