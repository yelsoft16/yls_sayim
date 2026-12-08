import frappe
from frappe.desk.query_report import run


def execute():
    # 1) AG 0005 müşterisi var mı?
    c = frappe.db.sql("SELECT name, customer_name, disabled FROM `tabCustomer` WHERE name LIKE '%%AG 0005%%' OR name LIKE 'AG+0005%%'", as_dict=True)
    print("## AG 0005 MÜŞTERİ")
    for x in c:
        print(f"| {x['name']} | {x['customer_name']} | pasif={x['disabled']} |")

    # 2) Bu müşteriye ait satışlar (URL filtreleriyle)
    res = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-30", "customer": "AG 0005"})
    rows = res.get("result") or []
    print(f"\n## RAPOR SONUCU: {len(rows)} satır")
    if rows:
        cols = [c2.get("fieldname") for c2 in res["columns"]]
        idx = cols.index("net_amount")
        tot = sum(float(r[idx] if not isinstance(r, dict) else r.get("net_amount", 0)) for r in rows)
        print(f"net_amount TOPLAM: {tot:,.2f} TL")
        print(f"ilk satır: {rows[0] if isinstance(rows[0], dict) else dict(zip(cols, rows[0]))}")
        print(f"son satır: {rows[-1] if isinstance(rows[-1], dict) else dict(zip(cols, rows[-1]))}")
        print(f"add_total_row flag: {res.get('add_total_row')}")
        print(f"skip_total_row: {res.get('skip_total_row')}")

    # 3) Report doküman mevcut durum
    r = frappe.db.sql("SELECT name, add_total_row, report_type FROM `tabReport` WHERE name='Tüm Satışlar Raporu'", as_dict=True)
    print(f"\n## REPORT: {r}")

    # 4) Aynı sorgu ham SQL ile (çapraz doğrulama)
    raw = frappe.db.sql(
        """
        SELECT COUNT(*) c, IFNULL(SUM(sii.net_amount),0) t
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.customer='AG 0005' AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        """, as_dict=True)[0]
    print(f"ham SQL: {raw['c']} satır | {raw['t']:,.2f} TL")
    return {}