import frappe


def execute():
    for vn in ("MAT-STE-2026-00381-1", "MAT-STE-2026-00637", "MAT-STE-2026-00748"):
        h = frappe.db.sql(
            "SELECT name, stock_entry_type, posting_date, work_order, remarks, owner FROM `tabStock Entry` WHERE name=%s", vn, as_dict=True)
        if not h:
            continue
        h = h[0]
        print("|", vn, "|", h["stock_entry_type"], "|", h["posting_date"], "| WO:", h["work_order"] or "-")
        if h["remarks"]:
            print("|   remarks:", str(h["remarks"])[:200])
        det = frappe.db.sql(
            """
            SELECT sed.item_code, i.item_name, sed.s_warehouse, sed.t_warehouse, sed.qty, sed.uom
            FROM `tabStock Entry Detail` sed LEFT JOIN `tabItem` i ON i.name=sed.item_code
            WHERE sed.parent=%s ORDER BY sed.idx
            """, vn, as_dict=True)
        for r in det:
            yon = "K" if r["s_warehouse"] else "H"
            wh = (r["s_warehouse"] or r["t_warehouse"] or "").replace(" - FURISAN", "")
            print(f"|   {yon} | {r['item_code']} | {(r['item_name'] or '')[:40]} | {wh} | {r['qty']} {r['uom']}")
        print()
    return {}