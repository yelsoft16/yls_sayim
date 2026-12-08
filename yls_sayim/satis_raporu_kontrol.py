import frappe


def execute():
    r = frappe.db.sql(
        """
        SELECT COUNT(*) fatura, SUM(si.base_net_total) net, SUM(si.base_total_taxes_and_charges) kdv,
               SUM(si.base_grand_total) grand,
               SUM(CASE WHEN si.is_return = 1 THEN 1 ELSE 0 END) iade_adet
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1 AND si.posting_date >= '2026-07-01' AND si.posting_date <= '2026-09-15'
        """,
        as_dict=True,
    )[0]
    print("## FATURA BAZLI KONTROL (01.07-15.09.2026)")
    print(f"- Onaylı satış faturası: {r['fatura']} (iade faturası: {r['iade_adet']})")
    print(f"- KDV hariç net toplam: {float(r['net'] or 0):,.2f} TL")
    print(f"- KDV toplamı: {float(r['kdv'] or 0):,.2f} TL")
    print(f"- KDV dahil genel toplam: {float(r['grand'] or 0):,.2f} TL")
    # iade satırları var mı
    iade = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, si.base_grand_total
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1 AND si.is_return = 1
          AND si.posting_date >= '2026-07-01' AND si.posting_date <= '2026-09-15'
        """,
        as_dict=True,
    )
    print(f"\n## İADE FATURALARI: {len(iade)}")
    for x in iade:
        print(f"| {x['posting_date']} | {x['name']} | {x['customer_name']} | {float(x['base_grand_total'] or 0):,.2f} |")
    return {}