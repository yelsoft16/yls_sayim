import frappe


def execute():
    print("### MML 0006 BIN SATIRLARI")
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='MML 0006'", as_dict=True):
        print("|", r["warehouse"], "| q:", r["actual_qty"], "| rate:", r["valuation_rate"], "| val:", f"{float(r['stock_value'] or 0):,.2f}")

    print("### MML 0006 SON 25 SLE")
    for r in frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty,
               qty_after_transaction, incoming_rate, outgoing_rate, valuation_rate, stock_value, stock_value_difference, is_cancelled
        FROM `tabStock Ledger Entry` WHERE item_code='MML 0006'
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 25
        """, as_dict=True):
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"], r["voucher_no"], "|", r["warehouse"][:18],
              "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"], "| in:", r["incoming_rate"], "| out:", r["outgoing_rate"],
              "| vr:", r["valuation_rate"], "| sv:", f"{float(r['stock_value'] or 0):,.2f}", "| svd:", f"{float(r['stock_value_difference'] or 0):,.2f}", "| ipt:", r["is_cancelled"])

    print("### MML 0006 FİYAT/ALIM GEÇMİŞİ (son 10 SLE öncesi)")
    n = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code='MML 0006' AND is_cancelled=0 AND docstatus=1", as_dict=True)[0]["c"]
    print("| TOPLAM_SLE |", n)

    # max valuation_rate olan SLE
    mx = frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, valuation_rate, stock_value_difference
           FROM `tabStock Ledger Entry` WHERE item_code='MML 0006' AND is_cancelled=0 AND docstatus=1
           ORDER BY valuation_rate DESC LIMIT 5""", as_dict=True)
    print("### EN YÜKSEK VALUATION_RATE'Lİ SLE")
    for r in mx:
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| act:", r["actual_qty"],
              "| rate:", r["valuation_rate"], "| svd:", f"{float(r['stock_value_difference'] or 0):,.2f}")

    # stock_value_difference toplamı = stock_value olmalı
    tot = frappe.db.sql(
        "SELECT SUM(stock_value_difference) s FROM `tabStock Ledger Entry` WHERE item_code='MML 0006' AND is_cancelled=0 AND docstatus=1", as_dict=True)[0]["s"]
    print("| SLE_SVD_TOPLAM |", f"{float(tot or 0):,.2f}")

    # Repost Item Valuation for MML 0006
    riv = frappe.db.sql("SELECT name, posting_date, status, warehouse, creation FROM `tabRepost Item Valuation` WHERE item_code='MML 0006' ORDER BY creation", as_dict=True)
    print("| RIV_MML0006 |", len(riv))
    for r in riv[:20]:
        print("|   RIV |", r["name"], "|", r["posting_date"], "|", r["status"], "|", r["warehouse"], "|", str(r["creation"])[:19])

    # üretim fiyatı vs: son manufacture SE
    print("### MML 0006 SON ÜRETİM (Manufacture)")
    for r in frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_no, sle.actual_qty, sle.incoming_rate, sle.valuation_rate, sle.stock_value_difference
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no
        WHERE sle.item_code='MML 0006' AND se.purpose='Manufacture' AND sle.is_cancelled=0 AND sle.docstatus=1
        ORDER BY sle.posting_date DESC LIMIT 8
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_no"], "| act:", r["actual_qty"], "| in:", r["incoming_rate"], "| vr:", r["valuation_rate"], "| svd:", f"{float(r['stock_value_difference'] or 0):,.2f}")
    return {}