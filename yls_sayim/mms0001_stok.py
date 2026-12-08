import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())
    print("### MMŞ 0001 - ŞEFTALİ KONSERVESİ 5/1 Kg TNK")
    tot_q = 0.0
    tot_v = 0.0
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='MMŞ 0001' ORDER BY warehouse", as_dict=True):
        tot_q += float(r["actual_qty"] or 0)
        tot_v += float(r["stock_value"] or 0)
        print("|", r["warehouse"], "| adet:", r["actual_qty"], "| değer:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.2f}")
    print("| TOPLAM STOK |", f"{tot_q:,.4f} ADET | değer:", f"{tot_v:,.2f}", "TL")

    # Son SLE doğrulaması
    last = frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction
        FROM `tabStock Ledger Entry` WHERE item_code='MMŞ 0001' AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 3
        """, as_dict=True)
    print("### SON HAREKETLER")
    for r in last:
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"], r["voucher_no"], "|", r["warehouse"], "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"])
    return {}