import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pi.bill_no, pi.status,
               pi.remarks,
               pii.item_code, pii.item_name, pii.qty, pii.stock_qty, pii.stock_uom, pii.uom,
               pii.base_rate, pii.base_net_amount, pi.base_net_total, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.name = 'ACC-PINV-2026-00384'
        ORDER BY pii.idx
        """,
        as_dict=True,
    )
    print("## ACC-PINV-2026-00384")
    for r in rows:
        print(f"tarih={r['posting_date']} | tedarikci={r['supplier_name']} | bill_no={r['bill_no']} | durum={r['status']}")
        print(f"  satir: {r['item_code']} - {r['item_name']} | miktar={r['stock_qty']} {r['stock_uom']} | birim_fiyat={r['base_rate']} | satir_top={r['base_net_amount']}")
        print(f"  fatura net={r['base_net_total']} | dahil={r['base_grand_total']}")
        print(f"  aciklama: {str(r['remarks'] or '')[:200]}")
    # Ayrıca MMV 0001-1 ile ilgili TÜM faturalar (kısa)
    rows2 = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code,
               pii.stock_qty, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code = 'MMV 0001-1'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print("\n## MMV 0001-1 TÜM ONAYLI FATURALAR")
    for r in rows2:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_code']} | {float(r['stock_qty'] or 0):,.2f} | {float(r['base_rate'] or 0):,.4f} | {float(r['base_net_amount'] or 0):,.2f} |")