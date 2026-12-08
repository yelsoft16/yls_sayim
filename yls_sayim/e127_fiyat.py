import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())
    print("### YRD  0002 — GIDA BOYASI E-127 ERYTHROSINE — STOK")
    tot = 0.0
    totv = 0.0
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='YRD  0002'", as_dict=True):
        tot += float(r["actual_qty"] or 0)
        totv += float(r["stock_value"] or 0)
        print("|", r["warehouse"], "| kg:", r["actual_qty"], "| değer:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")
    print("| TOPLAM |", f"{tot:,.4f} Kg | değer:", f"{totv:,.2f}", "TL")

    print()
    print("### SON SATIN ALMA FATURA SATIRLARI (onaylı PI)")
    for r in frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier, pi.supplier_name, pi.currency,
               pii.qty, pii.uom, pii.rate, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code='YRD  0002' AND pi.docstatus=1
        ORDER BY pi.posting_date DESC LIMIT 12
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", (r["supplier_name"] or r["supplier"] or "")[:34], "|", r["currency"],
              "| qty:", r["qty"], r["uom"], "| rate:", f"{float(r['rate'] or 0):,.4f}", "| TL rate:", f"{float(r['base_rate'] or 0):,.4f}", "| TL:", f"{float(r['base_net_amount'] or 0):,.2f}")

    print()
    print("### SON STOK GİRİŞLERİNDE BİRİM MALİYET (incoming_rate)")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, incoming_rate, valuation_rate
        FROM `tabStock Ledger Entry` WHERE item_code='YRD  0002' AND is_cancelled=0 AND docstatus=1 AND actual_qty>0
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 8
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "|", r["warehouse"], "| qty:", r["actual_qty"], "| in_rate:", f"{float(r['incoming_rate'] or 0):,.4f}", "| val_rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

    print()
    print("### SON HAREKETLER")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction
        FROM `tabStock Ledger Entry` WHERE item_code='YRD  0002' AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 5
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "|", r["warehouse"], "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"])
    return {}