import frappe

code = 'HMV 0002'

rows = frappe.db.sql("""
    SELECT
        pr.name AS evrak_no,
        pr.posting_date,
        pr.supplier,
        pr.grand_total,
        pri.qty,
        pri.rate,
        pri.amount,
        pri.uom
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = %s
    ORDER BY pr.posting_date ASC, pr.creation ASC, pri.idx ASC
""", (code,), as_dict=True)

print('| Tarih | Evrak No | Tedarikçi | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---|---:|---:|---:|')

if not rows:
    print('| - | Kayıt yok | - | - | - | - |')
else:
    total = 0.0
    total_amount = 0.0
    for r in rows:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"| {r.posting_date} | {r.evrak_no} | {sup} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
        total += float(r.qty or 0)
        total_amount += float(r.amount or 0)
    print(f"| **TOPLAM** | - | - | **{total:.2f}** | - | **{total_amount:.2f}** |")

    print(f"\nToplam irsaliye sayısı: {len(rows)}")
    print(f"Toplam miktar: {total:.2f} kg")
