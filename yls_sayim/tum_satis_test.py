import frappe
from frappe.desk.query_report import run


def execute():
    # Raporu API üzerinden çalıştır — farklı filtre kombinasyonlarıyla
    print("## TEST 1: Varsayılan filtreler (2026 yılı)")
    res = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26"})
    print(f"res tipi: {type(res)} | anahtarlar: {list(res.keys()) if isinstance(res, dict) else res}")
    cols = res.get("columns") or []
    data = res.get("result") or []
    print(f"sütun: {len(cols)} | satır: {len(data)}")
    for c in cols:
        print(f"| {c.get('fieldname')} | {c.get('label')} | {c.get('fieldtype')} | w={c.get('width')} |")
    print("\nilk 3 satır:")
    for r in data[:3]:
        print(f"| {r} |")

    print("\n## TEST 2: Müşteri filtresi")
    res2 = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26", "customer": "TÜRKMENLER GIDA MADDELERİ ve TİCARET LTD.ŞTİ."})
    print(f"satır: {len(res2.get('result', []))}")

    print("\n## TEST 3: Ürün filtresi (MMŞ 0001)")
    res3 = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26", "item_code": "MMŞ 0001"})
    d3 = res3.get("result", [])
    print(f"satır: {len(d3)}")
    top = sum(x.get("net_amount", 0) for x in d3 if isinstance(x, dict))
    print(f"toplam net_amount: {top:,.2f}")

    print("\n## TEST 4: Kısa tarih aralığı (Eylül)")
    res4 = run("Tüm Satışlar Raporu", filters={"from_date": "2026-09-01", "to_date": "2026-09-26"})
    print(f"satır: {len(res4.get('result', []))}")

    # Toplam doğrulama: ham SQL ile karşılaştır
    print("\n## ÇAPRAZ DOĞRULAMA (ham SQL)")
    raw = frappe.db.sql(
        """
        SELECT COUNT(*) c, IFNULL(SUM(sii.net_amount),0) t
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-26'
        """, as_dict=True)[0]
    print(f"ham: satır={raw['c']} | toplam={raw['t']:,.2f}")
    return {}