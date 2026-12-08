import frappe
from collections import defaultdict

# Ürün kodlarını ve gerçek ağırlıklarını doğru öğrenelim
# Çoğu ürün "Kg" biriminde olduğu için 1 kabul edilebilir
# Ama ADET birimli olanlar için gerçek ağırlıkları görelim

codes = ['HMDV 0001', 'HMDV 0002', 'MMD 0022', 'MMK 0028', 'MMK 0037',
         'MMV 0001-1', 'MMV 0007', 'MMV 0004', 'MMV 0002', 'MMV 0003', 'MMV 0003-1',
         'MMV 0014', 'MMV 0016']

print('## ÜRÜN BİRİM BİLGİLERİ')
print('| Ürün Kodu - Ürün Adı | Stok Birimi |')
print('|---|---|')
for code in codes:
    item = frappe.db.sql("""
        SELECT name, item_name, stock_uom
        FROM `tabItem`
        WHERE name = %s
    """, (code,), as_dict=True)
    if item:
        print(f"| {item[0]['name']} - {item[0]['item_name']} | {item[0]['stock_uom']} |")
