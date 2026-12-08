import frappe


def execute():
    # Mevcut Query Report örnekleri — yapı incelemesi
    for rn in ("Müşteri Sevkiyat Raporu", "stoklar"):
        r = frappe.get_doc("Report", rn)
        print(f"\n## {rn}")
        print(f"| type={r.report_type} | ref={r.ref_doctype} | module='{r.module}' | std={r.is_standard} |")
        print(f"| filters JSON: {r.filters}")
        print(f"| roles: {[x.role for x in (r.roles or [])]}")
        print(f"| query (ilk 500): {(r.query or '')[:500]}")
        print(f"| javascript (ilk 200): {(r.javascript or '')[:200]}")

    # Query Report filtresi nasıl tanımlanmış - ham DB
    print("\n\n## Müşteri Sevkiyat Raporu HAM")
    raw = frappe.db.sql("SELECT name, report_type, ref_doctype, module, is_standard, query, filters, json, disabled FROM `tabReport` WHERE name='Müşteri Sevkiyat Raporu'", as_dict=True)
    for x in raw:
        print(x)

    # Yeni rapor için: Sales Invoice alanları kontrol
    print("\n## SALES INVOICE ITEM ALANLARI (kontrol)")
    cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabSales Invoice Item`", as_dict=True)]
    print("net_rate var mı:", "net_rate" in cols, "| stock_qty:", "stock_qty" in cols, "| stock_uom:", "stock_uom" in cols)

    # Mevcut satış verisi örnek: 2026'nın ilk satışları
    print("\n## ÖRNEK VERİ (son 5 satış satırı)")
    rows = frappe.db.sql(
        """
        SELECT si.posting_date, si.name, si.customer_name, sii.item_code, sii.item_name, sii.qty, sii.uom,
               sii.rate, sii.net_rate, sii.amount, si.is_return
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE si.docstatus=1 ORDER BY si.posting_date DESC, si.name DESC LIMIT 5
        """, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:25]} | {r['item_code']} | {r['qty']} {r['uom']} | rate={r['rate']} | net={r['net_rate']} | iade={r['is_return']} |")

    # Toplam satır sayısı (tüm zamanlar)
    n = frappe.db.sql("SELECT COUNT(*) c FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name WHERE si.docstatus=1", as_dict=True)[0]["c"]
    print(f"\nToplam onaylı satış satırı (tüm zamanlar): {n}")
    n2 = frappe.db.sql("SELECT COUNT(*) c FROM `tabSales Invoice` WHERE docstatus=1", as_dict=True)[0]["c"]
    print(f"Toplam onaylı fatura: {n2}")
    return {}