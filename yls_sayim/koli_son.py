import frappe


def execute():
    # Karton koli kutu kalemleri (etiket/band/tava hariç)
    koli_kodlar = ["AMB 0018", "AMB 0023", "AMB 0034", "AMB 0048", "AMB 0071", "AMB 0074",
                   "AMB 0089", "AMB 0090", "AMB 0091", "AMB 0110", "AMB 0111", "AMB 142"]

    # 1) TÜM PI geçmişi (her docstatus)
    print("## KARTON KOLİ KUTULARIN TÜM FATURA GEÇMİŞİ (ds=0/1/2)")
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.docstatus, pi.supplier_name, pii.item_code, pii.item_name,
               pii.qty, pii.uom, pii.net_rate, pii.net_amount
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pii.item_code IN %(k)s
        ORDER BY pi.posting_date, pi.name
        """, {"k": koli_kodlar}, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['net_rate']} = {r['net_amount']} |")

    # 2) Stok giriş özeti (SLE)
    print("\n## STOK GİRİŞ ÖZETİ (kalem bazlı)")
    sle = frappe.db.sql(
        """
        SELECT item_code, voucher_type, COUNT(*) n, SUM(actual_qty) toplam
        FROM `tabStock Ledger Entry`
        WHERE item_code IN %(k)s AND actual_qty > 0
        GROUP BY item_code, voucher_type
        ORDER BY item_code, voucher_type
        """, {"k": koli_kodlar}, as_dict=True)
    print(f"({len(sle)})")
    for r in sle:
        print(f"| {r['item_code']} | {r['voucher_type']} | {r['n']} kayıt | +{r['toplam']} adet |")

    # 3) Son stok durumu
    print("\n## GÜNCEL STOK")
    b = frappe.db.sql(
        """
        SELECT item_code, SUM(actual_qty) bakiye
        FROM `tabStock Ledger Entry` WHERE item_code IN %(k)s
        GROUP BY item_code ORDER BY item_code
        """, {"k": koli_kodlar}, as_dict=True)
    for r in b:
        print(f"| {r['item_code']} | {r['bakiye']} adet |")

    # 4) BUR-KUT tedarikçisinin TÜM alımları (koli üreticisi)
    print("\n## BUR-KUT TEDARİKÇİSİNİN TÜM ALIMLARI (2026)")
    bk = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.docstatus, pii.item_code, pii.item_name, pii.qty, pii.net_rate, pii.net_amount
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pi.supplier LIKE '%%BUR-KUT%%' 
        ORDER BY pi.posting_date
        """, as_dict=True)
    print(f"({len(bk)})")
    for r in bk:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['item_code']} - {r['item_name']} | {r['qty']} @ {r['net_rate']} = {r['net_amount']} |")
    return {}