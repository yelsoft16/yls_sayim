import frappe


def num(v):
    return float(v or 0)


def execute():
    # MAT-STE-2026-00269 nedir?
    se = frappe.db.sql(
        "SELECT name, posting_date, posting_time, purpose, docstatus, work_order, from_warehouse, to_warehouse FROM `tabStock Entry` WHERE name = 'MAT-STE-2026-00269'",
        as_dict=True,
    )
    print("## MAT-STE-2026-00269")
    for r in se:
        print(f"| {r['name']} | {r['posting_date']} {r['posting_time']} | purpose={r['purpose']} | ds={r['docstatus']} | wo={r['work_order']} | {r['from_warehouse']} -> {r['to_warehouse']} |")
    rows = frappe.db.sql(
        "SELECT idx, item_code, item_name, transfer_qty, stock_uom, basic_rate, basic_amount, s_warehouse, t_warehouse FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00269' ORDER BY idx",
        as_dict=True,
    )
    print(f"satır: {len(rows)}")
    for r in rows:
        print(f"| {r['idx']} | {r['item_code']} - {r['item_name']} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | {num(r['basic_rate']):,.4f} | {num(r['basic_amount']):,.2f} | {r['s_warehouse'] or '-'} -> {r['t_warehouse'] or '-'} |")

    # MMV 0001-1 üretim fişleri (Manufacture) tam liste 28.07 dahil
    rows2 = frappe.db.sql(
        """
        SELECT se.posting_date, se.posting_time, se.name, se.docstatus,
               SUM(sed.transfer_qty) qty, MAX(sed.basic_rate) rate, SUM(sed.basic_amount) amt
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose = 'Manufacture' AND sed.item_code = 'MMV 0001-1'
          AND (sed.t_warehouse IS NOT NULL AND sed.t_warehouse != '')
        GROUP BY se.name, se.posting_date, se.posting_time, se.docstatus
        ORDER BY se.posting_date DESC, se.posting_time DESC LIMIT 8
        """,
        as_dict=True,
    )
    print("\n## MMV 0001-1 SON MANUFACTURE FİŞLERİ (tüm docstatus)")
    for r in rows2:
        print(f"| {r['posting_date']} {str(r['posting_time'])[:8]} | {r['name']} | ds={r['docstatus']} | {num(r['qty']):,.2f} | {num(r['rate']):,.4f} | {num(r['amt']):,.2f} |")

    # Item valuation method teyit
    v = frappe.db.sql("SELECT name, valuation_method FROM `tabItem` WHERE name IN ('MMV 0001-1','MMV 0001','MMV 0007')", as_dict=True)
    print("\n## DEĞERLEME YÖNTEMİ")
    for r in v:
        print(f"| {r['name']} | {r['valuation_method'] or '(tanımsız)'} |")
    return {}