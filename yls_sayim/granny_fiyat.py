import frappe


def execute():
    print("### HME 0003 — ELMA GRANNY — STOK")
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='HME 0003' ORDER BY warehouse", as_dict=True):
        print("|", r["warehouse"][:30], "| kg:", r["actual_qty"], "| değer:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

    print()
    print("### ONAYLI ALIŞ FATURA SATIRLARI (PI)")
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier, pi.supplier_name, pi.currency,
               pii.qty, pii.uom, pii.rate, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code='HME 0003' AND pi.docstatus=1
        ORDER BY pi.posting_date DESC
        """, as_dict=True)
    print("| KAYIT |", len(rows))
    for r in rows:
        print("|", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or r["supplier"] or "")[:36],
              "| qty:", r["qty"], r["uom"], "| rate:", f"{float(r['rate'] or 0):,.4f}", "| TL/kg:", f"{float(r['base_rate'] or 0):,.4f}", "| TL:", f"{float(r['base_net_amount'] or 0):,.2f}")

    print()
    print("### ALIŞ İRSALİYELERİ (PR)")
    rows2 = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.supplier_name, pri.qty, pri.uom, pri.rate, pri.base_rate
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code='HME 0003' AND pr.docstatus=1
        ORDER BY pr.posting_date DESC
        """, as_dict=True)
    print("| KAYIT |", len(rows2))
    for r in rows2:
        print("|", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or "")[:36], "| qty:", r["qty"], r["uom"], "| rate:", f"{float(r['rate'] or 0):,.4f}", "| TL/kg:", f"{float(r['base_rate'] or 0):,.4f}")

    print()
    print("### SON STOK GİRİŞLERİ (incoming_rate)")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, incoming_rate, valuation_rate
        FROM `tabStock Ledger Entry` WHERE item_code='HME 0003' AND is_cancelled=0 AND docstatus=1 AND actual_qty>0
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 10
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| qty:", r["actual_qty"], "| in_rate:", f"{float(r['incoming_rate'] or 0):,.4f}", "| val:", f"{float(r['valuation_rate'] or 0):,.4f}")
    return {}