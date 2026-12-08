import frappe


def num(v):
    return float(v or 0)


def execute():
    for fis in ("MAT-STE-2026-00473", "MAT-STE-2026-00437"):
        se = frappe.db.sql(
            "SELECT name, posting_date, posting_time, purpose, docstatus, work_order, remarks FROM `tabStock Entry` WHERE name=%s",
            fis, as_dict=True,
        )
        print(f"\n## {fis}")
        for r in se:
            print(f"| {r['name']} | {r['posting_date']} {r['posting_time']} | purpose={r['purpose']} | ds={r['docstatus']} | wo={r['work_order']} |")
        sat = frappe.db.sql(
            "SELECT idx, item_code, item_name, transfer_qty, stock_uom, basic_rate, basic_amount, s_warehouse, t_warehouse FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx",
            fis, as_dict=True,
        )
        for s in sat:
            tip = "ÇIKTI" if (s["t_warehouse"] and not s["s_warehouse"]) else "GİRİŞ"
            print(f"| {s['idx']} | {tip} | {s['item_code']} - {s['item_name']} | {num(s['transfer_qty']):,.2f} {s['stock_uom']} | {num(s['basic_rate']):,.4f} | {num(s['basic_amount']):,.2f} | {s['s_warehouse'] or '-'} -> {s['t_warehouse'] or '-'} |")
    return {}