import frappe
from collections import defaultdict

code = 'MMV 0001-1'  # VİŞNE KONSERVESİ 5/1 Kg TNK

print(f'## STOK HAREKETLERİ ({code}) - TÜMÜ')
print()

# Stock Ledger Entry'den tüm hareketleri çek
sle_rows = frappe.db.sql("""
    SELECT
        posting_date,
        posting_time,
        voucher_type,
        voucher_no,
        actual_qty,
        qty_after_transaction,
        warehouse,
        stock_value,
        valuation_rate,
        voucher_detail_no,
        company
    FROM `tabStock Ledger Entry`
    WHERE item_code = %s
      AND docstatus = 1
      AND is_cancelled = 0
    ORDER BY posting_date, posting_time, creation
""", (code,), as_dict=True)

print(f'Toplam stok hareketi: {len(sle_rows)}')

# Voucher type dağılımı
type_count = defaultdict(int)
type_qty = defaultdict(float)
for r in sle_rows:
    type_count[r['voucher_type']] += 1
    type_qty[r['voucher_type']] += float(r['actual_qty'] or 0)

print('\n## VOUCHER TYPE DAĞILIMI')
print('| Tip | Adet | Toplam Miktar |')
print('|---|---:|---:|')
for t in sorted(type_count.keys()):
    print(f"| {t} | {type_count[t]} | {type_qty[t]:.2f} |")

# Pozitif ve negatif ayrımı
print('\n## GİRİŞ ve ÇIKIŞ ANALİZİ')
giren = sum(float(r['actual_qty']) for r in sle_rows if float(r['actual_qty']) > 0)
cikan = sum(float(r['actual_qty']) for r in sle_rows if float(r['actual_qty']) < 0)
print(f'- Toplam GİRİŞ (pozitif hareket): {giren:.2f}')
print(f'- Toplam ÇIKIŞ (negatif hareket): {cikan:.2f}')
print(f'- NET (Giriş - Çıkış): {giren - cikan:.2f}')
print(f'- Son qty_after_transaction: {float(sle_rows[-1]["qty_after_transaction"] or 0) if sle_rows else 0}')

# Son 20 hareket
print('\n## SON 30 STOK HAREKETİ (girişler)')
giris_rows = [r for r in sle_rows if float(r['actual_qty']) > 0]
for r in giris_rows[-30:]:
    print(f"| {r['posting_date']} {r['posting_time']} | {r['voucher_type']} | {r['voucher_no']} | {float(r['actual_qty']):.2f} | {float(r['qty_after_transaction']):.2f} | {r['warehouse']} |")

print('\n## NEGATİF HAREKETLER (çıkışlar)')
cikis_rows = [r for r in sle_rows if float(r['actual_qty']) < 0]
for r in cikis_rows[:30]:
    print(f"| {r['posting_date']} {r['posting_time']} | {r['voucher_type']} | {r['voucher_no']} | {float(r['actual_qty']):.2f} | {float(r['qty_after_transaction']):.2f} | {r['warehouse']} |")
