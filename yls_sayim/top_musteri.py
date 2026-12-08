
import frappe
def execute():
    rows = frappe.db.sql(
        """
        SELECT si.customer, si.customer_name, COUNT(DISTINCT si.name) fatura,
               SUM(si.net_total) net, SUM(si.grand_total) brut
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
        GROUP BY si.customer, si.customer_name
        ORDER BY brut DESC LIMIT 15
        """, as_dict=True)
    print("## TOP 15 MÜŞTERİ")
    for i, r in enumerate(rows, 1):
        print(f"{i}. | {r['customer']} | {r['customer_name'][:40]} | {r['fatura']} fatura | {r['net']:,.2f} | {r['brut']:,.2f}")

    # kg satırları
    kg = frappe.db.sql(
        """
        SELECT sii.item_name, SUM(sii.qty) q, COUNT(*) n
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30' AND sii.uom='Kg'
        GROUP BY sii.item_name
        """, as_dict=True)
    print("\n## KG SATIRLARI")
    for r in kg:
        print(f"| {r['item_name']} | {r['q']} kg | {r['n']} satır |")
    return {}
