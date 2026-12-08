import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())
    print("### AMB 0012 — TENEKE KUTU 5/1 (ARMUT KONS)")
    tot = 0.0
    totv = 0.0
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='AMB 0012' ORDER BY warehouse", as_dict=True):
        q = float(r["actual_qty"] or 0)
        v = float(r["stock_value"] or 0)
        tot += q
        totv += v
        print("|", r["warehouse"], "| adet:", q, "| değer:", f"{v:,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")
    print("| TOPLAM |", f"{tot:,.4f} ADET | değer:", f"{totv:,.2f}", "TL")

    print()
    print("### SON 10 HAREKET (AMB 0012)")
    for r in frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction
        FROM `tabStock Ledger Entry` WHERE item_code='AMB 0012' AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 10
        """, as_dict=True):
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"], r["voucher_no"], "|", r["warehouse"], "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"])

    print()
    print("### SON 30 GÜN TOPLAM GİRİŞ/ÇIKIŞ")
    r = frappe.db.sql(
        """
        SELECT SUM(CASE WHEN actual_qty>0 THEN actual_qty ELSE 0 END) gin,
               SUM(CASE WHEN actual_qty<0 THEN actual_qty ELSE 0 END) cout,
               COUNT(*) n
        FROM `tabStock Ledger Entry` WHERE item_code='AMB 0012' AND is_cancelled=0 AND docstatus=1
          AND posting_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
        """, as_dict=True)[0]
    print("| giriş:", r["gin"], "| çıkış:", r["cout"], "| hareket:", r["n"])
    return {}