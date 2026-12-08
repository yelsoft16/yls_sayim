import frappe

CODES = ["MME 0001", "MME 0003"]


def execute():
    batches = [r["name"] for r in frappe.db.sql(
        "SELECT name FROM `tabBatch` WHERE item IN %(c)s", {"c": CODES}, as_dict=True)]
    print("BATCHES|", len(batches))

    sbe = {r["batch_no"]: r for r in frappe.db.sql("""
        SELECT sbe.batch_no, SUM(sbe.qty) neg, COUNT(*) n
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
        JOIN `tabStock Entry` se ON se.name = sabb.voucher_no
        WHERE sbe.batch_no IN %(b)s AND sabb.docstatus=1 AND sabb.is_cancelled=0
          AND sbe.is_cancelled=0 AND se.docstatus=1 AND se.stock_entry_type='Manufacture'
          AND sbe.qty < 0
        GROUP BY sbe.batch_no
    """, {"b": batches}, as_dict=True)}

    sle = {r["batch_no"]: r for r in frappe.db.sql("""
        SELECT sle.batch_no, SUM(sle.actual_qty) neg, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name = sle.voucher_no
        WHERE sle.item_code IN %(c)s AND IFNULL(sle.batch_no,'') != ''
          AND sle.voucher_type='Stock Entry' AND se.docstatus=1
          AND IFNULL(sle.is_cancelled,0)=0 AND se.stock_entry_type='Manufacture'
          AND sle.actual_qty < 0
        GROUP BY sle.batch_no
    """, {"c": CODES}, as_dict=True)}

    allb = sorted(set(sbe) | set(sle))
    print("SBE_ILE|", len(sbe), "| SLE_ILE|", len(sle))
    ok = True
    for b in allb:
        s = float((sbe.get(b) or {}).get("neg") or 0)
        l = float((sle.get(b) or {}).get("neg") or 0)
        m = "OK" if abs(s - l) < 0.005 else "FARK!"
        if m != "OK":
            ok = False
        print(f"CMP| {b} | SBE={s} | SLE={l} | {m}")
    print("XCHECK_OK|", ok)

    for b in ["MME 0001-2026/168/6", "MME 0003-2026/173/1", "MME 0003-2026/208-4"]:
        rows = frappe.db.sql("""
            SELECT DISTINCT sabb.voucher_no, se.posting_date, se.work_order
            FROM `tabSerial and Batch Entry` sbe
            JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
            LEFT JOIN `tabStock Entry` se ON se.name=sabb.voucher_no
            WHERE sbe.batch_no=%s AND sabb.docstatus=1 AND sabb.is_cancelled=0 AND sbe.is_cancelled=0
              AND sbe.qty<0
            ORDER BY se.posting_date
        """, b, as_dict=True)
        print("CONS|", b)
        for r in rows:
            outs = frappe.db.sql("""SELECT item_code, qty FROM `tabStock Entry Detail`
                WHERE parent=%s AND qty>0 ORDER BY idx""", r["voucher_no"], as_dict=True)
            print("   ", r["posting_date"], r["voucher_no"], r["work_order"], "->",
                  "; ".join(f"{x['item_code']} x{x['qty']:g}" for x in outs))
    print("DONE")