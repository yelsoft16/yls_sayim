import frappe


def num(v):
    return float(v or 0)


def execute():
    # Tedarikçi kartı ara
    sup = frappe.db.sql(
        """
        SELECT name, supplier_name, disabled FROM `tabSupplier`
        WHERE supplier_name LIKE '%MARTAŞ%' OR supplier_name LIKE '%MARTAS%' OR supplier_name LIKE '%MARTA%'
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## MARTAŞ BENZERİ TEDARİKÇİ KARTLARI")
    for s in sup:
        print(f"| {s['name']} | {s['supplier_name']} | pasif={s['disabled']} |")

    # Faturalar (tedarikçi adına göre)
    if sup:
        kodlar = tuple(s["name"] for s in sup)
        pi = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name AS fatura, pi.supplier, pi.supplier_name, pi.bill_no,
                   pi.docstatus, pi.status, pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total,
                   pi.currency, pi.is_return
            FROM `tabPurchase Invoice` pi
            WHERE pi.supplier IN %(k)s
            ORDER BY pi.posting_date DESC, pi.creation DESC
            """,
            {"k": kodlar},
            as_dict=True,
        )
        print(f"\n## MARTAŞ FATURALARI: {len(pi)}")
        print("| Tarih | Fatura | ds | Tedarikçi | bill_no | Durum | Net | KDV | Genel Toplam |")
        print("|---|---|---|---|---|---|---:|---:|---:|")
        for r in pi:
            print(f"| {r['posting_date']} | {r['fatura']} | {r['docstatus']} | {r['supplier_name']} | {r['bill_no'] or '-'} | {r['status']} | {num(r['base_net_total']):,.2f} | {num(r['base_total_taxes_and_charges']):,.2f} | {num(r['base_grand_total']):,.2f} |")
        # Satır detayları
        if pi:
            print("\n## FATURA SATIR DETAYLARI")
            for r in pi:
                items = frappe.db.sql(
                    "SELECT item_code, item_name, stock_qty, stock_uom, base_rate, base_net_amount FROM `tabPurchase Invoice Item` WHERE parent=%s ORDER BY idx",
                    r["fatura"], as_dict=True,
                )
                print(f"\n### {r['fatura']} | {r['posting_date']} | {r['supplier_name']} | ds={r['docstatus']}")
                for i in items:
                    print(f"| {i['item_code']} - {i['item_name']} | {num(i['stock_qty']):,.2f} {i['stock_uom']} | {num(i['base_rate']):,.4f} | {num(i['base_net_amount']):,.2f} |")

    # Alternatif: bill_no veya remarks içinde MARTAŞ
    print("\n## BİLL_NO/REMARKS İÇİNDE 'MARTAŞ'")
    alt = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pi.bill_no, pi.docstatus, pi.base_grand_total
        FROM `tabPurchase Invoice` pi
        WHERE pi.bill_no LIKE '%MARTA%' OR pi.remarks LIKE '%MARTA%'
        ORDER BY pi.posting_date DESC LIMIT 20
        """,
        as_dict=True,
    )
    print(f"toplam: {len(alt)}")
    for r in alt:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['bill_no']} | ds={r['docstatus']} | {num(r['base_grand_total']):,.2f} |")
    return {}