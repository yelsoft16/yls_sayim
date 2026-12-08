import frappe
from frappe.desk.query_report import run


def execute():
    # Şirket adını doğrula
    print("## ŞİRKETLER")
    comp = frappe.db.sql("SELECT name, abbr FROM `tabCompany`", as_dict=True)
    for c in comp:
        print(f"| {c['name']} | {c['abbr']} |")

    # Stock Balance rapor şeması
    print("\n## STOCK BALANCE FİLTRE DENEMELERİ")
    for f in [
        {"from_date": "2026-06-01", "to_date": "2026-10-07"},
        {"from_date": "2026-06-01", "to_date": "2026-10-07", "company": comp[0]["name"] if comp else "Furisan Gıda"},
        {"to_date": "2026-10-07"},
    ]:
        try:
            res = run("Stock Balance", filters=f)
            rows = res.get("result") or []
            cols = [c.get("fieldname") for c in (res.get("columns") or [])][:10]
            print(f"filtre={f} → {len(rows)} satır | kolonlar: {cols}")
            if rows:
                for r in rows[:5]:
                    if isinstance(r, dict):
                        print(f"|   n={len(rows)} ilk: {[(k, str(v)[:20]) for k, v in list(r.items())[:6]]}")
                break
        except Exception as e:
            print(f"filtre={f} → HATA: {str(e)[:150]}")

    # Bin özet — kullanıcının stok ekranında gördüğü
    print("\n## BİN ÖZETİ (toplam)")
    b = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(actual_qty) q, SUM(stock_value) v,
               SUM(CASE WHEN actual_qty != 0 THEN 1 ELSE 0 END) dolu
        FROM `tabBin`
        """, as_dict=True)[0]
    print(f"| {b['n']:,} kayıt | dolu: {b['dolu']:,} | miktar: {b['q']:,.2f} | değer: {b['v']:,.2f} |")

    # Depo bazında dolu
    print("\n## DEPO BAZINDA DOLU BIN")
    rows = frappe.db.sql(
        """
        SELECT warehouse, COUNT(*) n, SUM(actual_qty) q, SUM(stock_value) v
        FROM `tabBin` WHERE actual_qty != 0
        GROUP BY warehouse ORDER BY warehouse
        """, as_dict=True)
    for r in rows:
        print(f"| {r['warehouse']} | {r['n']:,} kalem | {r['q']:,.2f} | {r['v']:,.2f} |")
    return {}