import frappe


def num(v):
    return float(v or 0)


def execute():
    # Fatura adı/açıklamada doğalgaz
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.docstatus,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total, pi.status,
               pi.remarks
        FROM `tabPurchase Invoice` pi
        WHERE pi.docstatus = 1
          AND (pi.supplier_name LIKE '%DOĞALGAZ%' OR pi.supplier_name LIKE '%DOGALGAZ%'
               OR pi.remarks LIKE '%DOĞALGAZ%' OR pi.remarks LIKE '%DOGALGAZ%'
               OR pi.name LIKE '%GAZ%')
          AND pi.posting_date >= '2026-08-01' AND pi.posting_date <= '2026-08-31'
        ORDER BY pi.posting_date
        """,
        as_dict=True,
    )
    print(f"## AĞUSTOS 2026 DOĞALGAZ FATURALARI (ad/tedarikçi): {len(pi)}")
    for r in pi:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | bill={r['bill_no'] or '-'} | net={num(r['base_net_total']):,.2f} | kdv={num(r['base_total_taxes_and_charges']):,.2f} | dahil={num(r['base_grand_total']):,.2f} | {r['status']} |")

    # Kalem adında doğalgaz
    items = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no,
               pii.item_code, pii.item_name, pii.qty, pii.stock_uom, pii.uom,
               pii.base_rate, pii.base_net_amount, pii.price_list_rate
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1
          AND (pii.item_name LIKE '%DOĞALGAZ%' OR pii.item_name LIKE '%DOGALGAZ%' OR pii.item_name LIKE '%GAZ%')
          AND pi.posting_date >= '2026-07-01' AND pi.posting_date <= '2026-09-30'
        ORDER BY pi.posting_date
        """,
        as_dict=True,
    )
    print(f"\n## KALEM ADINDA GAZ GEÇEN FATURA SATIRLARI: {len(items)}")
    print("| Tarih | Fatura | Tedarikçi | Kalem | Miktar | Birim | Birim Fiyat | Tutar |")
    print("|---|---|---|---|---:|---|---:|---:|")
    for r in items:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['stock_uom']} | {r['uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")

    # Tedarikçi listesi gaz
    sup = frappe.db.sql(
        """
        SELECT name, supplier_name FROM `tabSupplier`
        WHERE supplier_name LIKE '%GAZ%' OR supplier_name LIKE '%DOĞAL%'
        """,
        as_dict=True,
    )
    print(f"\n## GAZ TEDARİKÇİ KARTLARI: {len(sup)}")
    for s in sup:
        print(f"| {s['name']} | {s['supplier_name']} |")
    return {}