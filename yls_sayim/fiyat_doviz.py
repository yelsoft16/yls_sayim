import frappe
import json


def num(v):
    return float(v or 0)


def execute():
    # 1) Dövizli faturaların kur ve TL karşılıkları + tüm dönem satırlarının base alanları
    print("## DÖVİZ/TL KUR DETAYI")
    rows = frappe.db.sql(
        """
        SELECT pi.name fatura, pi.posting_date, pi.currency, pi.conversion_rate,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total, pi.total, pi.net_total,
               pi.is_return, pi.update_stock, pi.return_against, pi.remarks,
               pii.item_code, pii.qty, pii.uom, pii.rate, pii.net_rate, pii.base_net_rate, pii.base_net_amount, pii.purchase_receipt
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.name IN ('ACC-PINV-2026-00001','ACC-PINV-2026-00219','ACC-PINV-2026-00065','ACC-PINV-2026-00329')
        ORDER BY pi.name, pii.idx
        """, as_dict=True)
    for r in rows:
        print(f"| {r['fatura']} | {r['posting_date']} | {r['currency']} | kur={num(r['conversion_rate'])} | item={r['item_code']} | {num(r['qty']):,.4f} {r['uom']} | rate={num(r['rate']):,.4f} | net_rate={num(r['net_rate']):,.4f} | base_net_rate={num(r['base_net_rate']):,.4f} | base_net_amt={num(r['base_net_amount']):,.2f} | PR={r['purchase_receipt'] or '-'} | update_stock={r['update_stock']} |")

    # 2) ACC-PINV-2026-00065 (kova) TÜM satırlar — kapak var mı
    print("\n## KOVA FATURASI ACC-PINV-2026-00065 TÜM SATIRLAR")
    k = frappe.db.sql(
        """
        SELECT pii.idx, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.rate, pii.net_rate, pii.net_amount, pii.description
        FROM `tabPurchase Invoice Item` pii WHERE pii.parent='ACC-PINV-2026-00065' ORDER BY pii.idx
        """, as_dict=True)
    for r in k:
        print(f"| {r['idx']} | {r['item_code']} | {r['item_name']} | {num(r['qty']):,.2f} {r['uom']} | {num(r['net_rate']):,.4f} | {num(r['net_amount']):,.2f} |")

    # KAPAK 6/1 diye kart var mı
    kp = frappe.db.sql(
        "SELECT name, item_name FROM `tabItem` WHERE item_name LIKE '%%KAPAK%%' AND item_name LIKE '%%6%%'",
        as_dict=True)
    print("KAPAK 6/1 kartları:", [(x["name"], x["item_name"]) for x in kp])

    # 3) Aroma tedarikçilerinin dönem içi tüm satırları (tamlık)
    print("\n## AROMA TEDARİKÇİLERİ DÖNEM SATIRLARI")
    a = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.net_rate, pi.currency
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
          AND (pi.supplier_name LIKE '%%HSN AROMA%%' OR pi.supplier_name LIKE '%%DÖHLER%%' OR pi.supplier_name LIKE '%%TGS%%'
               OR pi.supplier_name LIKE '%%SENSIENT%%' OR pi.supplier_name LIKE '%%AROMA%%')
        ORDER BY pi.posting_date
        """, as_dict=True)
    for r in a:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name'][:30]} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['uom']} | {num(r['net_rate']):,.4f} | {r['currency']} |")

    # 4) Dönemde PI item_name'de AROMA geçen satırlar (kart eşleşmesinden bağımsız)
    print("\n## PI SATIRLARINDA 'AROMA' (dönem, onaylı)")
    aa = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.net_rate
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
          AND (pii.item_name LIKE '%%AROMA%%' OR pii.item_name LIKE '%%VERİCİ%%')
        ORDER BY pi.posting_date
        """, as_dict=True)
    for r in aa:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name'][:30]} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} |")

    # 5) NİŞASTA/REZİSTAMYL tedarikçileri dönem satırları (tamlık)
    print("\n## NİŞASTA/AVİCEL/POTASYUM TEDARİKÇİLERİ DÖNEM")
    n = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.net_rate
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
          AND (pi.supplier_name LIKE '%%AZELİS%%' OR pi.supplier_name LIKE '%%ROTEL%%' OR pi.supplier_name LIKE '%%YİĞİTOĞLU%%'
               OR pi.supplier_name LIKE '%%OZAN%%' OR pi.supplier_name LIKE '%%REZİSTAMYL%%')
        ORDER BY pi.posting_date
        """, as_dict=True)
    for r in n:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name'][:28]} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} |")

    # 6) İade/düzeltme: bu kodlara dönemde is_return PI
    print("\n## İADE ARAŞTIRMASI (is_return=1, tüm zamanlar, bu kodlar)")
    ret = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pi.return_against, pii.item_code, pii.qty, pii.net_rate
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus IN (1,2) AND pi.is_return=1
          AND pii.item_code IN ('YHM 0001','YRD 0029','YRD 0062','YRD 0048','YRD 0013','YRD 0019','YRD 0020','YRD 0022','YRD 0043','AMB 0082','AMB 0082-1')
        ORDER BY pi.posting_date DESC
        """, as_dict=True)
    if not ret:
        print("iade yok")
    for r in ret:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_code']} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} |")

    # 7) Kova: PR-PI eşleşmesi kontrol (PI 00065 purchase_receipt alanı hangi satırda)
    print("\n## KOVA PR→PI EŞLEŞME")
    x = frappe.db.sql(
        """
        SELECT pii.purchase_receipt, pii.purchase_order, pi.name FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.name='ACC-PINV-2026-00065'
        """, as_dict=True)
    for r in x:
        print(f"| PI={r['name']} | PR={r['purchase_receipt'] or '-'} | PO={r['purchase_order'] or '-'} |")

    # 8) PR'de status kontrolü kova: MAT-PRE-2026-00002 status
    x2 = frappe.db.sql(
        "SELECT name, status, docstatus, per_billed FROM `tabPurchase Receipt` WHERE name IN ('MAT-PRE-2026-00002','MAT-PRE-2026-00016-1','MAT-PRE-2026-00110')",
        as_dict=True)
    for r in x2:
        print(f"| {r['name']} | status={r['status']} | ds={r['docstatus']} | per_billed={r['per_billed']} |")
    return {}