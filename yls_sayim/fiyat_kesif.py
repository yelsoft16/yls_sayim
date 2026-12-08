import frappe


def num(v):
    return float(v or 0)


def execute():
    cats = {
        "SEKER": "item_name LIKE '%%ŞEKER%%' OR item_name LIKE '%%SEKER%%'",
        "NISASTA": "item_name LIKE '%%NİŞASTA%%' OR item_name LIKE '%%NISASTA%%' OR item_name LIKE '%%RED.36%%'",
        "AVICEL": "item_name LIKE '%%AVİCEL%%' OR item_name LIKE '%%AVICEL%%'",
        "POTASYUM": "item_name LIKE '%%POTASYUM%%' OR item_name LIKE '%%SORBAT%%'",
        "AROMA": "item_name LIKE '%%AROMA%%'",
        "KOVA": "item_name LIKE '%%KOVA 6/1%%' OR item_name LIKE '%%KOVA 6 / 1%%' OR (item_name LIKE '%%KOVA%%' AND item_name LIKE '%%6/1%%')",
    }
    for cat, cond in cats.items():
        rows = frappe.db.sql(
            f"""
            SELECT name, item_name, item_group, stock_uom, disabled
            FROM `tabItem` WHERE ({cond}) AND item_group != 'MAMÜL'
            ORDER BY item_group, name
            """,
            as_dict=True,
        )
        print(f"\n## {cat}: {len(rows)}")
        for r in rows:
            # PI sayısı (2026 dönemi)
            n = frappe.db.sql(
                """
                SELECT COUNT(*) c FROM `tabPurchase Invoice Item` pii
                INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
                WHERE pii.item_code = %s AND pi.docstatus = 1
                  AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-09-22'
                """, r["name"], as_dict=True)[0]["c"]
            na = frappe.db.sql(
                """
                SELECT COUNT(*) c FROM `tabPurchase Invoice Item` pii
                INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
                WHERE pii.item_code = %s AND pi.docstatus = 1
                """, r["name"], as_dict=True)[0]["c"]
            print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} | PI-2026={n} | PI-tüm={na} |")
    return {}