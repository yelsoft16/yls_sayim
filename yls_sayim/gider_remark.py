import frappe


def execute():
    hedefler = [
        "730.01.0001", "730.01.0002", "730.01.0003", "730.01.0004", "730.01.0005",
        "760.01.0005", "760.01.0001", "730.02.0005", "770.01.0012", "770.08.0004",
        "770.04.0001", "770.07.0001", "770.01.0022", "730.03.0005", "770.01.0027",
        "770.01.0017", "770.08.0003",
    ]
    for kod in hedefler:
        print("###", kod)
        rows = frappe.db.sql(
            """
            SELECT g.posting_date, g.voucher_type, g.voucher_no, g.debit, g.credit, g.remarks
            FROM `tabGL Entry` g
            WHERE g.account LIKE %s AND g.posting_date BETWEEN '2026-01-01' AND CURDATE()
              AND g.is_cancelled=0 AND g.docstatus=1
            ORDER BY g.debit DESC LIMIT 5
            """, (kod + "%",), as_dict=True)
        for r in rows:
            print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| dr:", f"{float(r['debit']):,.2f}", "|", (r["remarks"] or "")[:90])
        print()
    return {}