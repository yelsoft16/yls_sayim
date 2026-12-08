import frappe


def execute():
    print("### HMDV 0002 DEPO BAZINDA GÜNCEL STOK")
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='HMDV 0002'", as_dict=True):
        print("|", r["warehouse"], "| adet:", r["actual_qty"], "| değer:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.2f}")

    print()
    print("### ÜRETİM ÖZETİ (4 fiş)")
    tot = frappe.db.sql(
        """
        SELECT SUM(sle.actual_qty) q, COUNT(DISTINCT sle.voucher_no) n,
               MIN(sle.posting_date) d1, MAX(sle.posting_date) d2
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND se.docstatus=1
        WHERE sle.item_code='HMDV 0002' AND se.purpose='Manufacture' AND sle.actual_qty>0 AND sle.is_cancelled=0
        """, as_dict=True)[0]
    print("|", f"{float(tot['q'] or 0):,.0f} adet | {tot['n']} fiş | {tot['d1']} -> {tot['d2']}")

    print()
    print("### TRANSFER TOPLAMI (Kocalar'a)")
    tr = frappe.db.sql(
        """
        SELECT sle.warehouse, SUM(sle.actual_qty) q
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND se.docstatus=1
        WHERE sle.item_code='HMDV 0002' AND se.purpose='Material Transfer' AND sle.is_cancelled=0
        GROUP BY sle.warehouse
        """, as_dict=True)
    for r in tr:
        print("|", r["warehouse"], "|", r["q"])

    print()
    print("### TOPLAM HAREKET (tüm zamanlar, iptaller hariç)")
    allm = frappe.db.sql(
        """
        SELECT SUM(actual_qty) q, COUNT(*) n
        FROM `tabStock Ledger Entry`
        WHERE item_code='HMDV 0002' AND is_cancelled=0 AND docstatus=1
        """, as_dict=True)[0]
    print("| net:", allm["q"], "| satır:", allm["n"])

    # WO detayları
    print()
    print("### WORK ORDER'LAR")
    for r in frappe.db.sql(
        """
        SELECT name, qty, produced_qty, status, planned_start_date
        FROM `tabWork Order`
        WHERE name IN ('MFG-WO-2026-00152','MFG-WO-2026-00157','MFG-WO-2026-00162','MFG-WO-2026-00170')
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "| qty:", r["qty"], "| produced:", r["produced_qty"], "|", r["status"], "|", r["planned_start_date"])
    return {}