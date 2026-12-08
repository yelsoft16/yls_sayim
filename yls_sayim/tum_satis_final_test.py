import frappe
from frappe.desk.query_report import run


def execute():
    # 1) Tam dönem testi
    res = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26"})
    cols = [c.get("fieldname") for c in res["columns"]]
    data = res["result"]
    print(f"## TAM DÖNEM: {len(cols)} sütun | {len(data)} satır")
    print(f"sütunlar: {cols}")

    # Toplam tutar (net_amount) ve miktar kırılımı
    tot = sum(float(r["net_amount"] if isinstance(r, dict) else r[cols.index("net_amount")]) for r in data)
    print(f"toplam net tutar: {tot:,.2f} TL")

    # Ham SQL ile çapraz doğrulama
    raw = frappe.db.sql(
        """
        SELECT COUNT(*) c, IFNULL(SUM(sii.net_amount),0) t
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-26'
        """, as_dict=True)[0]
    print(f"ham SQL: {raw['c']} satır | {raw['t']:,.2f} TL | fark: {tot - float(raw['t']):,.2f}")

    # 2) Müşteri filtresi — gerçek müşteri kodu ile
    c = frappe.db.sql("SELECT customer FROM `tabSales Invoice` WHERE docstatus=1 ORDER BY posting_date DESC LIMIT 1", as_dict=True)[0]["customer"]
    res2 = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26", "customer": c})
    print(f"\n## MÜŞTERİ FİLTRESİ ({c}): {len(res2['result'])} satır")

    # 3) Ürün filtresi
    res3 = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26", "item_code": "MMŞ 0001"})
    print(f"## ÜRÜN FİLTRESİ (MMŞ 0001): {len(res3['result'])} satır")

    # 4) Filtresiz (varsayılan = tüm zamanlar)
    res4 = run("Tüm Satışlar Raporu", filters={})
    print(f"## FİLTRESİZ: {len(res4['result'])} satır")

    # 5) İade satırı kontrolü
    iade = [r for r in data if (r["is_return"] if isinstance(r, dict) else 0) == 1]
    print(f"\n## İADE SATIRLARI: {len(iade)}")

    # 6) Son 5 satır (tarih sıralı DESC kontrolü)
    print("\n## İLK 5 SATIR (en yeni):")
    for r in data[:5]:
        if isinstance(r, dict):
            print(f"| {r['posting_date']} | {r['invoice']} | {r['customer_name'][:30]} | {r['item_name'][:35]} | {r['qty']} {r['uom']} | {r['net_rate']:,.2f} | {r['net_amount']:,.2f} |")

    # 7) Rapor özeti/execution
    print(f"\n## execution_time: {res.get('execution_time')}")
    print(f"add_total_row: {res.get('add_total_row')}")
    return {}