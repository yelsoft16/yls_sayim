import frappe


def execute():
    item_code = "HMK 0004"
    print(f"=== {item_code} - KİRAZ (BEYAZ) | 2026 Alımları ===\n")

    item = frappe.get_doc("Item", item_code)
    print(f"Item: {item.name} - {item.item_name} | {item.stock_uom}\n")

    rows = frappe.db.sql("""
        SELECT pri.parent, pri.qty, pri.rate, pri.amount, pr.posting_date, pr.supplier, pr.docstatus
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_code = %s
          AND pr.docstatus = 1
          AND pr.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
        ORDER BY pr.posting_date ASC
    """, (item_code,), as_dict=True)

    if not rows:
        print("2026 yılı içinde alış bulunamadı.")
        return

    print(f"{'Tarih':<12} {'Fiş No':<22} {'Tedarikçi':<14} {'Miktar (Kg)':>12} {'Birim Fiyat':>14} {'Tutar':>16}")
    print("-" * 100)
    toplam_qty = 0
    toplam_amount = 0
    for r in rows:
        toplam_qty += r.qty
        toplam_amount += r.amount
        print(f"{str(r.posting_date):<12} {r.parent:<22} {r.supplier or '':<14} {r.qty:>12,.2f} {r.rate or 0:>14,.4f} {r.amount or 0:>16,.2f}")

    print("-" * 100)
    print(f"TOPLAM: {toplam_qty:,.2f} Kg | {toplam_amount:>16,.2f} TL")
    print(f"Alış irsaliyesi sayısı: {len(rows)}")

    # Faturalardan da karşılaştırma
    print("\n=== Purchase Invoice Eşleşmeleri ===\n")
    inv_rows = frappe.db.sql("""
        SELECT pii.parent, pii.qty, pii.rate, pii.amount, pi.posting_date, pi.supplier
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code = %s
          AND pi.docstatus = 1
          AND pi.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
    """, (item_code,), as_dict=True)

    if inv_rows:
        inv_q = sum(r.qty for r in inv_rows)
        inv_a = sum(r.amount for r in inv_rows)
        print(f"Fatura kalemi sayısı: {len(inv_rows)}")
        print(f"Toplam fatura miktarı: {inv_q:,.2f} Kg | {inv_a:,.2f} TL")
    else:
        print("Fatura eşleşmesi bulunamadı.")
