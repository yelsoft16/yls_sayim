import frappe
from collections import defaultdict

raw_sapli = 'HMV 0001'
raw_sapsiz = 'HMV 0002'
konserve_1_1 = 'MMV 0004'  # VİŞNE KONSERVESİ 1/1 Kg TNK

# 1/1 konservesi üreten evraklar
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code = %s
      )
    ORDER BY se.posting_date
""", (konserve_1_1,), as_dict=True)

print(f'## 1/1 KONSERVE ÜRETEN EVRAKLAR: {len(se_list)}')

# Her evraktaki tüm kalemler
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (s['name'],), as_dict=True)

    print(f'\n### {s["name"]} - {s["posting_date"]}')
    print('| Yön | Ürün Kodu | Ürün Adı | Miktar |')
    print('|---|---|---|---:|')
    sapli = 0.0
    sapsiz = 0.0
    kutu = 0.0
    for it in items:
        yon = "ÜRETİLEN" if it['t_warehouse'] else ("KULLANILAN" if it['s_warehouse'] else "DİĞER")
        print(f"| {yon} | {it['item_code']} | {it['item_name']} | {float(it['qty']):.2f} |")
        if it['s_warehouse']:
            if it['item_code'] == raw_sapli:
                sapli += float(it['qty'] or 0)
            elif it['item_code'] == raw_sapsiz:
                sapsiz += float(it['qty'] or 0)
        if it['t_warehouse'] and it['item_code'] == konserve_1_1:
            kutu += float(it['qty'] or 0)

    print(f'\n- Saplı kullanım: {sapli:.2f} kg')
    print(f'- Sapsız kullanım: {sapsiz:.2f} kg')
    if kutu > 0:
        print(f'- **1/1 kutu: {kutu:.0f}**')
        if sapsiz > 0:
            print(f'- **Sapsız / kutu: {sapsiz / kutu:.4f} kg/kutu**')
        if sapli > 0:
            print(f'- Saplı / kutu: {sapli / kutu:.4f} kg/kutu')
        if (sapli + sapsiz) > 0:
            print(f'- Toplam hammadde / kutu: {(sapli + sapsiz) / kutu:.4f} kg/kutu')
