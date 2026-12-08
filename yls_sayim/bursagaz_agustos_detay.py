import frappe


def num(v):
    return float(v or 0)


def execute():
    rows = frappe.db.sql(
        """
        SELECT pii.idx, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.base_rate,
               pii.base_net_amount, pii.description, pii.item_tax_template
        FROM `tabPurchase Invoice Item` pii
        WHERE pii.parent = 'ACC-PINV-2026-00577'
        ORDER BY pii.idx
        """,
        as_dict=True,
    )
    print("## ACC-PINV-2026-00577 SATIRLARI (Ağustos doğalgaz)")
    print("| # | Kalem | Miktar | UOM | Birim Fiyat | Tutar | Açıklama |")
    print("|---|---|---|---:|---:|---:|---|")
    for r in rows:
        print(f"| {r['idx']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} | {r['uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} | {str(r['description'] or '')[:80]} |")

    # tedarikçi faturası ekleri / ek dosyalar
    docs = frappe.db.sql(
        """
        SELECT name, file_name, file_url, attached_to_name
        FROM `tabFile`
        WHERE attached_to_doctype = 'Purchase Invoice' AND attached_to_name = 'ACC-PINV-2026-00577'
        """,
        as_dict=True,
    )
    print(f"\n## EKLİ DOSYALAR: {len(docs)}")
    for d in docs:
        print(f"| {d['file_name']} | {d['file_url']} |")

    # tedarikçi fatura detayı (baskı/ek alanlar)
    tax = frappe.db.sql(
        """
        SELECT pr.parenttype, pr.account_head, pr.base_tax_amount
        FROM `tabPurchase Taxes and Charges` pr
        WHERE pr.parent = 'ACC-PINV-2026-00577'
        """,
        as_dict=True,
    )
    print(f"\n## VERGİ KALEMLERİ: {len(tax)}")
    for t in tax:
        print(f"| {t['account_head']} | {num(t['base_tax_amount']):,.2f} |")
    return {}