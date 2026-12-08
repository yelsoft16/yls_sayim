import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) "PORTAKAL" geçen tüm fatura satırları
    print("## 'PORTAKAL' GEÇEN TÜM FATURA SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.docstatus,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_name LIKE '%PORTAKAL%' OR pii.item_code LIKE '%PORTAKAL%'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"toplam: {len(rows)}")
    for r in rows[:30]:
        print(f"| {r['posting_date']} | {r['fatura']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")

    # 2) HM 0002'nin tüm stok hareketleri - nereden girmiş?
    print("\n## HM 0002 - TÜM STOK HAREKETLERİ (SLE)")
    sle = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.incoming_rate,
               sle.warehouse, sle.is_cancelled
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'HM 0002'
        ORDER BY sle.posting_date, sle.posting_time
        """,
        as_dict=True,
    )
    print(f"toplam: {len(sle)}")
    for s in sle:
        print(f"| {s['posting_date']} | {s['voucher_type']} | {s['voucher_no']} | {num(s['actual_qty']):,.2f} | giriş={num(s['incoming_rate']):,.4f} | {s['warehouse']} | iptal={s['is_cancelled']} |")

    # 3) HMP 0004 dili ve MMP 0008 faturaları (bilgi)
    print("\n## HMP 0004 PORTAKAL KABUĞU DİLİM FATURALARI")
    rows2 = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.docstatus,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code = 'HMP 0004' OR pii.item_name LIKE '%KABUĞU DİLİM%'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"toplam: {len(rows2)}")
    for r in rows2:
        print(f"| {r['posting_date']} | {r['fatura']} | ds={r['docstatus']} | {r['supplier_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} |")

    # 4) Genel: 'KABUK' geçen alışlar
    print("\n## 'KABUK'/'KABU' GEÇEN TÜM FATURALAR")
    rows3 = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.docstatus,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_name LIKE '%KABU%'
        ORDER BY pi.posting_date DESC LIMIT 30
        """,
        as_dict=True,
    )
    print(f"toplam: {len(rows3)}")
    for r in rows3:
        print(f"| {r['posting_date']} | {r['fatura']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} |")
    return {}