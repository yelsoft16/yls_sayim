import frappe


def execute():
    print("### SON FATURA DETAYI — ACC-PINV-2026-01013")
    h = frappe.db.sql(
        "SELECT name, posting_date, supplier_name, currency, conversion_rate, docstatus, net_total, total_taxes_and_charges, grand_total, status FROM `tabPurchase Invoice` WHERE name='ACC-PINV-2026-01013'",
        as_dict=True)[0]
    print("|", h)
    for r in frappe.db.sql(
        """
        SELECT item_code, item_name, qty, uom, rate, net_rate, amount, net_amount, base_net_rate,
               discount_percentage, item_tax_template
        FROM `tabPurchase Invoice Item` WHERE parent='ACC-PINV-2026-01013'
        """, as_dict=True):
        print("| SATIR |", r)

    print()
    print("### JOKEY PURCHASE RECEIPT SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pri.item_code, pri.item_name, pri.qty, pri.uom, pri.rate, pri.stock_uom_rate
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pr.docstatus=1 AND (pr.supplier LIKE '%%JOKEY%%' OR pr.supplier_name LIKE '%%JOKEY%%')
        ORDER BY pr.posting_date DESC LIMIT 10
        """, as_dict=True)
    print("| KAYIT |", len(rows))
    for r in rows:
        print("|", r)

    print()
    print("### AMB 0082 / AMB 0082-1 STOK")
    for code in ("AMB 0082", "AMB 0082-1"):
        for r in frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code=%s", (code,), as_dict=True):
            print("|", code, "|", r["warehouse"][:22], "| qty:", r["actual_qty"], "| value:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

    print()
    print("### AMB 0082 SON 5 ALIŞ (PI)")
    for r in frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pii.qty, pii.rate, pii.net_rate
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code='AMB 0082' AND pi.docstatus=1 ORDER BY pi.posting_date DESC LIMIT 5
        """, as_dict=True):
        print("|", r)
    return {}