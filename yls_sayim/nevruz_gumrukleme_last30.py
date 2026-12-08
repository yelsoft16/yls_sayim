import frappe
from datetime import date, timedelta


def norm(s):
    return (s or '').lower().replace('ı', 'i').replace('İ', 'i').replace('ğ', 'g').replace('ü', 'u').replace('ş', 's').replace('ö', 'o').replace('ç', 'c')


def execute():
    end_date = date(2026, 7, 3)
    start_date = end_date - timedelta(days=30)

    # 1) Supplier search
    suppliers = frappe.db.sql("""
        SELECT name, supplier_name
        FROM `tabSupplier`
        ORDER BY name
    """, as_dict=True)
    matched_suppliers = [s for s in suppliers if ('nevruz' in norm(s.name) or 'nevruz' in norm(s.supplier_name) or 'gumruk' in norm(s.name) or 'gumruk' in norm(s.supplier_name))]

    print('| Tedarikçi Kodu | Tedarikçi Adı |')
    print('|---|---|')
    if matched_suppliers:
        for s in matched_suppliers:
            print(f'| {s.name} | {s.supplier_name} |')
    else:
        print('| - | Eşleşen tedarikçi bulunamadı |')

    # 2) Last 30 day purchase invoices by supplier_name/name/remarks/item description
    rows = frappe.db.sql("""
        SELECT
            p.name AS evrak_no,
            p.posting_date,
            p.supplier,
            p.supplier_name,
            p.grand_total,
            p.currency,
            p.remarks
        FROM `tabPurchase Invoice` p
        WHERE p.docstatus = 1
          AND p.posting_date BETWEEN %(start_date)s AND %(end_date)s
        ORDER BY p.posting_date DESC, p.creation DESC, p.name DESC
    """, {"start_date": start_date, "end_date": end_date}, as_dict=True)

    filtered = []
    for r in rows:
        text = norm(' '.join([r.evrak_no or '', r.supplier or '', r.supplier_name or '', r.remarks or '']))
        if 'nevruz' in text or 'gumruk' in text:
            filtered.append(r)

    # 3) If still empty, inspect purchase rows where supplier master name matched something close
    print('\n| Tarih | Evrak No | Tedarikçi | Tutar | Para Birimi | Açıklama |')
    print('|---|---|---|---:|---|---|')
    if not filtered:
        print('| - | Kayıt bulunamadı | - | - | - | - |')
    else:
        for r in filtered:
            supplier_name = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier_name or r.supplier or ''
            remarks = (r.remarks or '').replace('\n', ' ').strip() or '-'
            print(f"| {r.posting_date} | {r.evrak_no} | {supplier_name} | {float(r.grand_total or 0):.2f} | {r.currency or ''} | {remarks} |")

    print(f"\nDönem: {start_date} - {end_date}")
    print(f"Bulunan fatura sayısı: {len(filtered)}")

    # 4) If the supplier is not found, print the closest invoice text hints for manual confirmation
    if not matched_suppliers:
        print('\nYakın eşleşme ipuçları:')
        hints = []
        for r in rows:
            text = norm(' '.join([r.evrak_no or '', r.supplier or '', r.supplier_name or '', r.remarks or '']))
            if 'gumruk' in text or 'nevruz' in text:
                hints.append((r.posting_date, r.evrak_no, r.supplier_name or r.supplier or '', r.remarks or ''))
        for h in hints[:10]:
            print(f'- {h[0]} | {h[1]} | {h[2]} | {h[3]}')
