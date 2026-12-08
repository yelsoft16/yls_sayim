import frappe


def execute():
    # Mükerrer kart tespiti: aynı normalize isimli birden fazla müşteri kodu
    rows = frappe.db.sql(
        """
        SELECT si.customer, si.customer_name, COUNT(DISTINCT si.name) fatura, SUM(si.grand_total) brut
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
        GROUP BY si.customer, si.customer_name
        ORDER BY si.customer_name, si.customer
        """, as_dict=True)
    import re
    from collections import defaultdict
    grup = defaultdict(list)
    for r in rows:
        key = re.sub(r"\s+", " ", (r["customer_name"] or "").upper().strip())
        grup[key].append(r)

    print("## AYNI İSİMLİ ÇOKLU KART (dönemde satışı olanlar)")
    n = 0
    for k, lst in sorted(grup.items()):
        if len(lst) > 1:
            n += 1
            print(f"### {k[:60]}")
            for r in lst:
                print(f"|   {r['customer']} | {r['fatura']} fatura | {r['brut']:,.2f} |")
    print(f"\nçoklu kart grubu: {n}")

    # EMRE/SERDAR özel kontrol
    print("\n## ÖZEL: EMRE / SERDAR / ALTIN / TÜRKMEN kartları")
    for kw in ("EMRE GIDA", "SERDAR GIDA", "ALTINO", "TÜRKMENLER"):
        r = frappe.db.sql(
            """
            SELECT si.customer, si.customer_name, COUNT(DISTINCT si.name) f, SUM(si.grand_total) b
            FROM `tabSales Invoice` si
            WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
              AND UPPER(si.customer_name) LIKE %s
            GROUP BY si.customer, si.customer_name ORDER BY si.customer
            """, f"%{kw}%", as_dict=True)
        print(f"-- {kw}:")
        for x in r:
            print(f"|   {x['customer']} | {x['customer_name'][:55]} | {x['f']} | {x['b']:,.2f} |")
    return {}