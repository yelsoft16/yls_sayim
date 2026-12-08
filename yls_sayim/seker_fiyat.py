import frappe


def execute():
    print("### YHM 0001 — ŞEKER")
    print("| ITEM |", frappe.db.sql("SELECT item_name, item_group, stock_uom, disabled, last_purchase_rate FROM `tabItem` WHERE name='YHM 0001'", as_dict=True))
    print("| BIN")
    for r in frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='YHM 0001' ORDER BY warehouse", as_dict=True):
        print("|   ", r["warehouse"][:24], "| qty:", r["actual_qty"], "| value:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

    print("| SON PI SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pii.qty, pii.uom, pii.rate, pii.net_rate, pii.stock_uom_rate, pi.currency
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code='YHM 0001' AND pi.docstatus=1 ORDER BY pi.posting_date DESC LIMIT 10
        """, as_dict=True)
    print("|   kayıt:", len(rows))
    for r in rows:
        print("|   |", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or "")[:36], "| qty:", r["qty"], r["uom"], "| rate:", r["rate"], "| net:", r["net_rate"], "| st:", r["stock_uom_rate"], "|", r["currency"])

    print("| SON PR SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.supplier_name, pri.qty, pri.uom, pri.rate, pri.stock_uom_rate
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code='YHM 0001' AND pr.docstatus=1 ORDER BY pr.posting_date DESC LIMIT 10
        """, as_dict=True)
    print("|   kayıt:", len(rows))
    for r in rows:
        print("|   |", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or "")[:36], "| qty:", r["qty"], r["uom"], "| rate:", r["rate"])

    print("| SON 8 STOK HAREKETİ")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate, valuation_rate, qty_after_transaction
        FROM `tabStock Ledger Entry` WHERE item_code='YHM 0001' AND docstatus=1 AND is_cancelled=0
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 8
        """, as_dict=True):
        print("|   |", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| act:", r["actual_qty"], "| in:", f"{float(r['incoming_rate'] or 0):,.4f}", "| val:", f"{float(r['valuation_rate'] or 0):,.4f}", "| qat:", r["qty_after_transaction"])
    return {}