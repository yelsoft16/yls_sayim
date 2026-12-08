import frappe


def execute():
    print("### PURCHASE RECEIPT SATIRLARI (YRD  0002)")
    rows = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.supplier_name, pri.qty, pri.uom, pri.rate, pri.base_rate
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code='YRD  0002' AND pr.docstatus=1
        ORDER BY pr.posting_date DESC LIMIT 10
        """, as_dict=True)
    if not rows:
        print("| KAYIT YOK")
    for r in rows:
        print("|", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or "")[:40], "| qty:", r["qty"], r["uom"], "| rate:", f"{float(r['rate'] or 0):,.4f}", "| TL:", f"{float(r['base_rate'] or 0):,.4f}")

    print()
    print("### MAT-RECO-2026-00144 DETAYI")
    h = frappe.db.sql(
        "SELECT name, posting_date, company, docstatus FROM `tabStock Reconciliation` WHERE name='MAT-RECO-2026-00144'", as_dict=True)
    print("| HEADER |", h)
    for r in frappe.db.sql(
        """
        SELECT item_code, warehouse, qty, valuation_rate, current_qty, current_valuation_rate
        FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00144'
        """, as_dict=True):
        print("|", r["item_code"], "|", r["warehouse"], "| hedef qty:", r["qty"], "| hedef rate:", f"{float(r['valuation_rate'] or 0):,.4f}",
              "| mevcut qty:", r["current_qty"], "| mevcut rate:", f"{float(r['current_valuation_rate'] or 0):,.4f}")

    print()
    print("### GEÇMİŞ DEĞERLEME ORANLARI (SLE valuation_rate, girişler)")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, actual_qty, valuation_rate, incoming_rate
        FROM `tabStock Ledger Entry` WHERE item_code='YRD  0002' AND is_cancelled=0 AND docstatus=1
          AND actual_qty>0 ORDER BY posting_date ASC
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| qty:", r["actual_qty"], "| val_rate:", f"{float(r['valuation_rate'] or 0):,.4f}", "| in_rate:", f"{float(r['incoming_rate'] or 0):,.4f}")
    return {}