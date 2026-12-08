import frappe


def execute():
    for code in ("HM 0002", "MMP 0008", "YMM 0021"):
        print("###", code)
        it = frappe.db.sql("SELECT item_name, item_group, stock_uom, disabled, last_purchase_rate FROM `tabItem` WHERE name=%s", (code,), as_dict=True)
        print("| ITEM |", it)
        for r in frappe.db.sql(
            "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code=%s ORDER BY warehouse", (code,), as_dict=True):
            print("| BIN |", r["warehouse"][:24], "| qty:", r["actual_qty"], "| value:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

        print("| SON PI SATIRLARI")
        rows = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.supplier_name, pii.qty, pii.uom, pii.rate, pii.net_rate, pii.stock_uom_rate, pii.base_net_rate
            FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pii.item_code=%s AND pi.docstatus=1 ORDER BY pi.posting_date DESC LIMIT 5
            """, (code,), as_dict=True)
        print("|   kayıt:", len(rows))
        for r in rows:
            print("|   |", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or "")[:34], "| qty:", r["qty"], r["uom"], "| rate:", r["rate"], "| net:", r["net_rate"], "| st:", r["stock_uom_rate"])

        print("| SON PR SATIRLARI")
        rows = frappe.db.sql(
            """
            SELECT pr.posting_date, pr.name, pr.supplier_name, pri.qty, pri.uom, pri.rate, pri.stock_uom_rate
            FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
            WHERE pri.item_code=%s AND pr.docstatus=1 ORDER BY pr.posting_date DESC LIMIT 5
            """, (code,), as_dict=True)
        print("|   kayıt:", len(rows))
        for r in rows:
            print("|   |", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or "")[:34], "| qty:", r["qty"], r["uom"], "| rate:", r["rate"])

        print("| SON STOK GİRİŞLERİ (incoming_rate)")
        for r in frappe.db.sql(
            """
            SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate, valuation_rate
            FROM `tabStock Ledger Entry` WHERE item_code=%s AND docstatus=1 AND is_cancelled=0 AND actual_qty>0
            ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 5
            """, (code,), as_dict=True):
            print("|   |", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| qty:", r["actual_qty"], "| in:", f"{float(r['incoming_rate'] or 0):,.4f}", "| val:", f"{float(r['valuation_rate'] or 0):,.4f}")
        print()
    return {}