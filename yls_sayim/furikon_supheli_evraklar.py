import frappe
from collections import defaultdict

furikon = 'MMV 0007'

# Şüpheli evraklar
supheli_evraklar = [
    'MAT-STE-2026-00154',  # 16843.76 kg sapsız → 255 kutu (66 kg/kutu!)
    'MAT-STE-2026-00162',  # 14247.10 kg sapsız → 107 kutu (133 kg/kutu!)
    'MAT-STE-2026-00169',  # 18505.30 kg sapsız → 233 kutu (79 kg/kutu!)
    'MAT-STE-2026-00173-1', # 20687.60 kg sapsız → 317 kutu (65 kg/kutu!)
    'MAT-STE-2026-00177',  # 0 kg sapsız → 43 kutu (HİÇ HİÇ?)
]

print('## ŞÜPHELİ EVRAKLARIN DETAYLI İNCELEMESİ\n')

for evrak in supheli_evraklar:
    print(f'\n### {evrak}')
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (evrak,), as_dict=True)
    
    print('| Yön | Ürün Kodu | Ürün Adı | Miktar | Birim |')
    print('|---|---|---|---:|---|')
    
    for it in items:
        yon = "ÜRETİLEN" if it['t_warehouse'] else ("KULLANILAN" if it['s_warehouse'] else "DİĞER")
        print(f"| {yon} | {it['item_code']} | {it['item_name']} | {float(it['qty']):.2f} | {it.get('uom') or ''} |")
    
    # Hızlı analiz
    sapsiz = sum(float(it['qty'] or 0) for it in items if it['s_warehouse'] and it['item_code'] == 'HMV 0002')
    furikon_out = sum(float(it['qty'] or 0) for it in items if it['t_warehouse'] and it['item_code'] == 'MMV 0007')
    konserve_5_1_out = sum(float(it['qty'] or 0) for it in items if it['t_warehouse'] and it['item_code'] == 'MMV 0001-1')
    puree_5_1_out = sum(float(it['qty'] or 0) for it in items if it['t_warehouse'] and it['item_code'] == 'MMV 0002')
    suyu_5_1_out = sum(float(it['qty'] or 0) for it in items if it['t_warehouse'] and it['item_code'] == 'MMV 0003')
    
    print(f'\n**Analiz:**')
    print(f'- Sapsız vişne: {sapsiz:.2f} kg')
    print(f'- Üretilen FURİKON: {furikon_out:.0f}')
    print(f'- Üretilen 5/1 Konserve: {konserve_5_1_out:.0f}')
    print(f'- Üretilen 5/1 Püre: {puree_5_1_out:.0f}')
    print(f'- Üretilen 5/1 Suyu: {suyu_5_1_out:.0f}')
    if furikon_out > 0:
        print(f'- Sapsız / FURİKON oranı: {sapsiz / furikon_out:.2f} kg/kutu')
    if konserve_5_1_out > 0:
        print(f'- Sapsız / 5/1 Konserve oranı: {sapsiz / konserve_5_1_out:.2f} kg/kutu')
