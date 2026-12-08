import frappe


def execute():
    # 1) Geniş item taraması: PEC/PECTO/JEL YAPICI/UNIPECTINE/OBIPECTIN
    print("## GENİŞ ITEM TARAMASI")
    for kw in ("%PEC%", "%JELLING%", "%JELATİN%", "%STABILIZER%", "%STABİLİZ%", "%UNIPECTINE%", "%OBİPECTIN%", "%APA 103%"):
        rows = frappe.db.sql("SELECT name, item_name, item_group, disabled FROM `tabItem` WHERE item_name LIKE %s OR name LIKE %s LIMIT 15", (kw, kw), as_dict=True)
        if rows:
            print(f"-- {kw}: {len(rows)}")
            for r in rows:
                print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | pasif={r['disabled']} |")

    # 2) Tedarikçilerde PECT/PEKT
    print("\n## TEDARİKÇİLERDE PEKT/PECT")
    s = frappe.db.sql("SELECT name, supplier_name, disabled FROM `tabSupplier` WHERE supplier_name LIKE '%%PEKT%%' OR supplier_name LIKE '%%PECT%%' LIMIT 15", as_dict=True)
    for r in s:
        print(f"| {r['name']} | {r['supplier_name']} | pasif={r['disabled']} |")
    if not s:
        print("(yok)")

    # 3) YRD 0012 item detayı ve last_purchase_rate
    print("\n## 4 PEKTİN KARTININ DETAYI")
    d = frappe.db.sql(
        "SELECT name, item_name, description, last_purchase_rate, standard_rate, valuation_rate, disabled, creation FROM `tabItem` WHERE name IN ('YRD 0007','YRD 0012','YRD 0027','YRD 0045')", as_dict=True)
    for r in d:
        print(f"| {r['name']} | {r['item_name']} | son_alım={r['last_purchase_rate']} | standard={r['standard_rate']} | değerleme={r['valuation_rate']} | oluşturma={str(r['creation'])[:16]} |")

    # 4) Tüketim fişlerinin detayı (hangı üretimde kullanıldı)
    print("\n## TÜKETİM FİŞLERİNİN DETAYI")
    for vno in ("MAT-STE-2026-00047", "MAT-STE-2026-00489"):
        se = frappe.db.sql("SELECT name, posting_date, purpose, docstatus, from_warehouse, to_warehouse FROM `tabStock Entry` WHERE name=%s", vno, as_dict=True)
        for r in se:
            print(f"### {r['name']} | {r['posting_date']} | {r['purpose']} | ds={r['docstatus']}")
        det = frappe.db.sql("SELECT item_code, item_name, qty, s_warehouse, t_warehouse FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx", vno, as_dict=True)
        for r in det:
            print(f"|   {r['item_code']} - {r['item_name']} | {r['qty']} | {r['s_warehouse']} → {r['t_warehouse']} |")

    # 5) 2026 TÜM stok hareketlerinde 'PEC' geçen fiş (voucher bazlı genel)
    print("\n## 2026 STOCK ENTRY'LERDE ITEM ADINDA PEC")
    se2 = frappe.db.sql(
        """
        SELECT sed.parent, se.posting_date, se.purpose, sed.item_code, sed.item_name, sed.qty
        FROM `tabStock Entry Detail` sed INNER JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE sed.item_name LIKE '%%PEC%%' OR sed.item_name LIKE '%%PEKT%%'
        ORDER BY se.posting_date DESC LIMIT 30
        """, as_dict=True)
    print(f"({len(se2)})")
    for r in se2:
        print(f"| {r['posting_date']} | {r['parent']} | {r['purpose']} | {r['item_code']} - {r['item_name']} | {r['qty']} |")

    # 6) Purchase Order'da pekt (sipariş var mı)
    print("\n## PURCHASE ORDER'DA PEKT")
    po = frappe.db.sql(
        """
        SELECT po.name, po.transaction_date, po.docstatus, po.supplier_name, poi.item_code, poi.item_name, poi.qty
        FROM `tabPurchase Order` po INNER JOIN `tabPurchase Order Item` poi ON poi.parent=po.name
        WHERE poi.item_code IN ('YRD 0007','YRD 0012','YRD 0027','YRD 0045')
        ORDER BY po.transaction_date DESC LIMIT 20
        """, as_dict=True)
    print(f"({len(po)})")
    for r in po:
        print(f"| {r['transaction_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} | {r['qty']} |")
    return {}