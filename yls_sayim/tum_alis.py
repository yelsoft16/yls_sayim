import frappe
from datetime import datetime

def execute():
    start = "2026-06-04"
    
    # === ALIS FATURALARI ===
    pinv = frappe.db.sql("""
        SELECT 
            pi.name AS evrak_no,
            pi.supplier,
            pi.posting_date,
            pii.item_code,
            pii.item_name,
            pii.qty,
            pii.uom,
            pii.rate,
            pii.amount,
            'Alış Faturası' AS tip
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pi.docstatus = 1
          AND pi.posting_date >= %s
        ORDER BY pi.posting_date DESC, pi.name
    """, (start,), as_dict=True)
    
    # === ALIS IRSALIYELERI ===
    prec = frappe.db.sql("""
        SELECT 
            pr.name AS evrak_no,
            pr.supplier,
            pr.posting_date,
            pri.item_code,
            pri.item_name,
            pri.qty,
            pri.uom,
            pri.rate,
            pri.amount,
            'Alış İrsaliyesi' AS tip
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pr.docstatus = 1
          AND pr.posting_date >= %s
        ORDER BY pr.posting_date DESC, pr.name
    """, (start,), as_dict=True)
    
    all_items = list(pinv) + list(prec)
    all_items.sort(key=lambda x: (x.posting_date, x.evrak_no), reverse=True)
    
    total_amount = 0
    print(f"4 HAZIRAN 2026'DAN İTİBAREN TÜM ALIMLAR")
    print(f"Toplam kalem: {len(all_items)}")
    print("=" * 120)
    print(f"{'Tarih':<12} {'Evrak No':<24} {'Tedarikçi':<30} {'Ürün Kodu':<14} {'Ürün Adı':<28} {'Miktar':>10} {'Birim Fiyat':>12} {'Tutar':>14}")
    print("-" * 120)
    
    for row in all_items:
        supplier_name = frappe.db.get_value("Supplier", row.supplier, "supplier_name") or row.supplier
        print(f"{str(row.posting_date):<12} {row.evrak_no:<24} {supplier_name[:28]:<30} {row.item_code:<14} {row.item_name[:26]:<28} {row.qty:>10.2f} {row.rate:>12.2f} {row.amount:>14.2f}")
        total_amount += row.amount or 0
    
    print("-" * 120)
    print(f"{'TOPLAM':>112} {total_amount:>14,.2f} TRY")
    
    # Ürün bazında özet
    from collections import defaultdict
    item_summary = defaultdict(lambda: {"qty": 0, "amount": 0})
    for row in all_items:
        key = (row.item_code, row.item_name)
        item_summary[key]["qty"] += row.qty or 0
        item_summary[key]["amount"] += row.amount or 0
    
    print(f"\nURUN BAZINDA OZET ({len(item_summary)} farkli urun):")
    sorted_items = sorted(item_summary.items(), key=lambda x: x[1]["amount"], reverse=True)
    for (code, name), data in sorted_items:
        print(f"  {code} | {name[:40]:<42} | {data['qty']:>10.2f} | {data['amount']:>14,.2f} TRY")
    
    print(f"\nTOPLAM HARCAMA: {total_amount:,.2f} TRY")

if __name__ == "__main__":
    execute()
