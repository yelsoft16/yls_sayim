import frappe


def execute():
    genel = frappe.db.sql(
        """
        SELECT COUNT(*) toplam, MIN(transaction_date) ilk, MAX(transaction_date) son,
               MIN(DATE(creation)) ilk_kayit, MAX(DATE(creation)) son_kayit
        FROM `tabPurchase Order`
        """,
        as_dict=True,
    )[0]
    print("## PO GENEL DURUM")
    print(f"- Toplam PO: {genel['toplam']} | İlk sipariş tarihi: {genel['ilk']} | Son sipariş tarihi: {genel['son']}")
    print(f"- İlk kayıt: {genel['ilk_kayit']} | Son kayıt: {genel['son_kayit']}")

    print("\n## AYLIK DAĞILIM (transaction_date)")
    ay = frappe.db.sql(
        """
        SELECT DATE_FORMAT(transaction_date, '%%Y-%%m') ay, COUNT(*) adet, SUM(base_grand_total) tutar
        FROM `tabPurchase Order` GROUP BY 1 ORDER BY 1 DESC LIMIT 18
        """,
        as_dict=True,
    )
    for a in ay:
        print(f"| {a['ay']} | {a['adet']} | {float(a['tutar'] or 0):,.2f} |")

    print("\n## KAYIT (creation) AYINA GÖRE EYLÜL 2026")
    eyl = frappe.db.sql(
        """
        SELECT po.name, po.transaction_date, DATE(po.creation) kayit, po.docstatus, po.supplier_name,
               po.base_net_total, po.base_grand_total
        FROM `tabPurchase Order` po
        WHERE DATE(po.creation) >= '2026-09-01' AND DATE(po.creation) <= '2026-09-30'
        ORDER BY po.creation
        """,
        as_dict=True,
    )
    print(f"Kayıt sayısı: {len(eyl)}")
    for r in eyl:
        print(f"| {r['name']} | sipariş={r['transaction_date']} | kayıt={r['kayit']} | docstatus={r['docstatus']} | {r['supplier_name']} | {float(r['base_grand_total'] or 0):,.2f} |")

    print("\n## SON 15 PO (transaction_date DESC)")
    son = frappe.db.sql(
        """
        SELECT name, transaction_date, DATE(creation) kayit, docstatus, supplier_name, base_grand_total
        FROM `tabPurchase Order` ORDER BY transaction_date DESC LIMIT 15
        """,
        as_dict=True,
    )
    for r in son:
        print(f"| {r['name']} | {r['transaction_date']} | kayıt={r['kayit']} | ds={r['docstatus']} | {r['supplier_name']} | {float(r['base_grand_total'] or 0):,.2f} |")
    return {}