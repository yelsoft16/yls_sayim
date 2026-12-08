import frappe


def execute():
    # 1) MME/MMD kodlarının tamamı + üretim sayısı
    print("## TÜM MME/MMD KODLARININ ÜRETİM DURUMU (docstatus=1, Manufacture, hedef depo)")
    rows = frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.disabled,
          (SELECT COUNT(DISTINCT se.name) FROM `tabStock Entry Detail` sed
           INNER JOIN `tabStock Entry` se ON se.name = sed.parent
           WHERE sed.item_code = i.name AND se.docstatus=1 AND se.purpose='Manufacture'
             AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != '') AS uretim_fis,
          (SELECT COALESCE(SUM(sed.qty),0) FROM `tabStock Entry Detail` sed
           INNER JOIN `tabStock Entry` se ON se.name = sed.parent
           WHERE sed.item_code = i.name AND se.docstatus=1 AND se.purpose='Manufacture'
             AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != '') AS uretim_adet
        FROM `tabItem` i
        WHERE (i.name LIKE 'MME%%' OR i.name LIKE 'MMD%%')
        ORDER BY i.name
        """, as_dict=True)
    (6)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['name']} | {r['item_name']} | pasif={r['disabled']} | üretim_fiş={r['uretim_fis']} | üretim_adet={r['uretim_adet']} |")

    # 2) Kod varyantı kontrolü: '%MME 0007%' her yerde
    print("\n## 'MME 0007' BENZERİ KOD ARAMASI (boşluk/varyant)")
    v1 = frappe.db.sql("SELECT DISTINCT item_code FROM `tabStock Entry Detail` WHERE item_code LIKE '%%MME%%0007%%'", as_dict=True)
    print(f"Stock Entry Detail: {[r['item_code'] for r in v1]}")
    v2 = frappe.db.sql("SELECT DISTINCT item_code FROM `tabStock Ledger Entry` WHERE item_code LIKE '%%MME%%0007%%'", as_dict=True)
    print(f"SLE: {[r['item_code'] for r in v2]}")
    v3 = frappe.db.sql("SELECT name, item_name FROM `tabItem` WHERE name LIKE '%%0007%%' AND (name LIKE 'MME%%' OR name LIKE 'MMD%%')", as_dict=True)
    print(f"Item: {[(r['name'], r['item_name']) for r in v3]}")

    # 3) MME 0007 BOM'u ile ilişkili Work Order / Job Card var mı
    print("\n## BOM-MME 0007-001 BAĞLANTILI BELGELER")
    for tbl, col in [("tabWork Order", "bom_no"), ("tabJob Card", "bom_no"), ("tabStock Entry", "bom_no")]:
        try:
            c = frappe.db.sql(f"SELECT COUNT(*) c FROM `{tbl}` WHERE `{col}`='BOM-MME 0007-001'", as_dict=True)[0]["c"]
            print(f"| {tbl}: {c} |")
        except Exception as e:
            print(f"| {tbl}: hata {str(e)[:40]} |")

    # 4) MME 0007 son 60 gün dahil tüm giriş kaynakları özet
    print("\n## MME 0007 TÜM HAREKET ÖZETİ (voucher tipine göre)")
    s = frappe.db.sql(
        """
        SELECT voucher_type, COUNT(*) n, SUM(actual_qty) toplam
        FROM `tabStock Ledger Entry` WHERE item_code='MME 0007'
        GROUP BY voucher_type
        """, as_dict=True)
    for r in s:
        print(f"| {r['voucher_type']} | {r['n']} kayıt | net {r['toplam']} |")
    return {}