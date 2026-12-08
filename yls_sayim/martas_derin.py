import frappe


def num(v):
    return float(v or 0)


def execute():
    # Marmara Tarımsal varyantları
    sup = frappe.db.sql(
        """
        SELECT name, supplier_name FROM `tabSupplier`
        WHERE supplier_name LIKE '%MARMARA TARIM%' OR supplier_name LIKE '%TARIMSAL%'
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## 'MARMARA TARIM / TARIMSAL' TEDARİKÇİLER")
    for s in sup:
        print(f"| {s['name']} | {s['supplier_name']} |")

    # Tüm faturalarda remarks/aciklama icinde martaş
    r1 = frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pi.supplier_name, pi.bill_no, pi.docstatus, pi.base_grand_total
        FROM `tabPurchase Invoice` pi
        WHERE pi.remarks LIKE '%MARTA%' OR pi.remarks LIKE '%MARMARA TARIM%'
        ORDER BY pi.posting_date DESC LIMIT 30
        """,
        as_dict=True,
    )
    print(f"\n## PI REMARKS 'MARTA/MARMARA TARIM': {len(r1)}")
    for r in r1:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['bill_no']} | ds={r['docstatus']} | {num(r['base_grand_total']):,.2f} |")

    # Fatura satır açıklamalarında
    r2 = frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pi.supplier_name, pii.item_name, pii.description
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.description LIKE '%MARTA%' OR pii.item_name LIKE '%MARTA%'
        ORDER BY pi.posting_date DESC LIMIT 30
        """,
        as_dict=True,
    )
    print(f"\n## SATIR AÇIKLAMALARINDA 'MARTA': {len(r2)}")
    for r in r2:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_name']} | {str(r['description'] or '')[:80]} |")

    # Adres/iletişim kartı detayı: SM 0003 ne zaman oluşturulmuş
    s3 = frappe.db.sql(
        "SELECT name, supplier_name, creation, modified, disabled FROM `tabSupplier` WHERE name='SM 0003'",
        as_dict=True,
    )
    print("\n## SM 0003 KART DETAYI")
    for s in s3:
        print(f"| {s['name']} | {s['supplier_name']} | oluşturma={s['creation']} | pasif={s['disabled']} |")

    # Tedarikçiye ait Contact/Address
    addr = frappe.db.sql(
        "SELECT parent, address_line1, city FROM `tabAddress` WHERE parenttype='Supplier' AND parent='SM 0003'",
        as_dict=True,
    )
    print(f"adres kaydı: {len(addr)}")
    for a in addr:
        print(f"| {a['address_line1']} | {a['city']} |")
    return {}