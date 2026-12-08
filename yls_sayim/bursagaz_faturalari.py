import frappe


def num(v):
    return float(v or 0)


def execute():
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.bill_no, pi.supplier_name, pi.docstatus, pi.status,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total, pi.remarks,
               pii.idx, pii.item_code, pii.item_name, pii.qty, pii.stock_uom, pii.uom,
               pii.base_rate, pii.base_net_amount, pii.price_list_rate, pii.description
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pi.supplier = 'SB 0023' AND pi.docstatus = 1
          AND pi.posting_date >= '2026-07-01' AND pi.posting_date <= '2026-09-30'
        ORDER BY pi.posting_date, pi.name, pii.idx
        """,
        as_dict=True,
    )
    print(f"## BURSAGAZ FATURALARI (onaylı, 07-09/2026): {len(rows)} satır")
    if not rows:
        # docstatus dahil tümü
        print("\n(Tüm docstatus'lerle tekrar deneniyor...)")
        rows = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name AS fatura, pi.bill_no, pi.supplier_name, pi.docstatus, pi.status,
                   pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total, pi.remarks,
                   pii.item_code, pii.item_name, pii.qty, pii.stock_uom, pii.uom,
                   pii.base_rate, pii.base_net_amount
            FROM `tabPurchase Invoice` pi
            INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
            WHERE pi.supplier = 'SB 0023'
            ORDER BY pi.posting_date DESC, pi.name, pii.idx
            """,
            as_dict=True,
        )
        print(f"\n## BURSAGAZ TÜM KAYITLAR: {len(rows)} satır")
    print("| Tarih | Fatura | bill_no | docstatus | Tedarikçi | Kalem | Miktar | Birim Fiyat | Tutar |")
    print("|---|---|---|---|---|---|---:|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['bill_no'] or '-'} | {r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} | {r['status']} |")
    if rows:
        print("\n## FATURA BAŞLIKLARI")
        gorulen = set()
        for r in rows:
            k = (r['fatura'], str(r['posting_date']), r['bill_no'], r['docstatus'])
            if k in gorulen:
                continue
            gorulen.add(k)
            print(f"| {r['posting_date']} | {r['fatura']} | bill={r['bill_no'] or '-'} | ds={r['docstatus']} | net={num(r['base_net_total'] or 0):,.2f} | kdv={num(r['base_total_taxes_and_charges'] or 0):,.2f} | dahil={num(r['base_grand_total'] or 0):,.2f} | remarks={str(r['remarks'] or '')[:60]} |")
    return {"satir": len(rows)}