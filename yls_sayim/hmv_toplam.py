import frappe


def execute():
    items = ["HMV 0001", "HMV 0002"]
    today = frappe.utils.today()
    print(f"=== HMV 0001 ve HMV 0002 | Bugüne Kadar Toplam Alışlar ===\n")

    for item_code in items:
        print(f"--- {item_code} ---")
        # Item bilgisi
        item_name = frappe.db.get_value("Item", item_code, "item_name") or item_code
        uom = frappe.db.get_value("Item", item_code, "stock_uom")
        print(f"  {item_name} | {uom}")

        # Purchase Receipt Item üzerinden alışlar
        rows = frappe.db.sql("""
            SELECT pri.parent, pri.qty, pri.rate, pri.amount, pr.posting_date, pr.supplier, pr.docstatus
            FROM `tabPurchase Receipt Item` pri
            INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
            WHERE pri.item_code = %s
              AND pr.docstatus = 1
            ORDER BY pr.posting_date ASC
        """, (item_code,), as_dict=True)

        toplam_qty = 0
        toplam_amount = 0
        for r in rows:
            toplam_qty += r.qty
            toplam_amount += r.amount

        print(f"  Purchase Receipt kayıtları: {len(rows)}")
        print(f"  Toplam alınan miktar       : {toplam_qty:,.2f} {uom}")
        print(f"  Toplam alış tutarı         : {toplam_amount:,.2f} TL")

        # Faturalardan (Purchase Invoice) da kontrol
        invoice_rows = frappe.db.sql("""
            SELECT pii.parent, pii.qty, pii.rate, pii.amount, pi.posting_date, pi.supplier, pi.docstatus
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE pii.item_code = %s
              AND pi.docstatus = 1
        """, (item_code,), as_dict=True)

        inv_qty = sum(r.qty for r in invoice_rows)
        inv_amount = sum(r.amount for r in invoice_rows)
        print(f"  Purchase Invoice kayıtları: {len(invoice_rows)}")
        print(f"  Fatura toplam miktar       : {inv_qty:,.2f} {uom}")
        print(f"  Fatura toplam tutar        : {inv_amount:,.2f} TL")

        # Yıllık karşılaştırma
        rows_2026 = [r for r in rows if str(r.posting_date) >= "2026-01-01"]
        qty_2026 = sum(r.qty for r in rows_2026)
        amount_2026 = sum(r.amount for r in rows_2026)
        print(f"  2026 yılı alış miktarı    : {qty_2026:,.2f} {uom} | {amount_2026:,.2f} TL")
        print()

    # Karşılaştırma için yan yana
    print("=== Özet Tablo ===\n")
    print(f"{'Ürün':<10} {'Toplam Alış':>14} {'Birim':<6} {'Tutar (TL)':>14} {'2026 Miktar':>14}")
    print("-" * 70)
    for item_code in items:
        rows = frappe.db.sql("""
            SELECT pri.qty, pri.amount, pr.posting_date
            FROM `tabPurchase Receipt Item` pri
            INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
            WHERE pri.item_code = %s AND pr.docstatus = 1
        """, (item_code,), as_dict=True)
        uom = frappe.db.get_value("Item", item_code, "stock_uom")
        total_q = sum(r.qty for r in rows)
        total_a = sum(r.amount for r in rows)
        q2026 = sum(r.qty for r in rows if str(r.posting_date) >= "2026-01-01")
        print(f"{item_code:<10} {total_q:>14,.2f} {uom:<6} {total_a:>14,.2f} {q2026:>14,.2f}")
