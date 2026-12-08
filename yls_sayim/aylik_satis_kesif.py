import frappe


def execute():
    # 1) Aylara göre faturalı satış genel bakış
    print("## AYLIK SATIŞ ÖZETİ (onaylı faturalar)")
    aylar = frappe.db.sql(
        """
        SELECT DATE_FORMAT(si.posting_date, '%%Y-%%m') ay,
               COUNT(DISTINCT si.name) fatura, COUNT(*) satir,
               SUM(si.net_total) net, SUM(si.total_taxes_and_charges) kdv, SUM(si.grand_total) dahil
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1
          AND si.posting_date >= '2026-06-01' AND si.posting_date <= '2026-09-30'
        GROUP BY ay ORDER BY ay
        """, as_dict=True)
    for r in aylar:
        print(f"| {r['ay']} | {r['fatura']} fatura | {r['satir']} satır | net={r['net']:,.2f} | kdv={r['kdv']:,.2f} | dahil={r['dahil']:,.2f} |")

    # 2) Birim çeşitleri (hangi UOM'lar var)
    print("\n## KULLANILAN BİRİMLER")
    uoms = frappe.db.sql(
        """
        SELECT sii.uom, COUNT(*) n, SUM(sii.qty) toplam
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1
          AND si.posting_date >= '2026-06-01' AND si.posting_date <= '2026-09-30'
        GROUP BY sii.uom ORDER BY n DESC
        """, as_dict=True)
    for r in uoms:
        print(f"| {r['uom']} | {r['n']} satır | {r['toplam']:,.2f} |")

    # 3) Müşteri sayısı
    m = frappe.db.sql(
        """
        SELECT COUNT(DISTINCT si.customer) musteri, COUNT(DISTINCT si.name) fatura
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1
          AND si.posting_date >= '2026-06-01' AND si.posting_date <= '2026-09-30'
        """, as_dict=True)[0]
    print(f"\n## müşteri: {m['musteri']} | fatura: {m['fatura']}")

    # 4) İade kontrolü
    iade = frappe.db.sql(
        """
        SELECT COUNT(*) c, SUM(si.net_total) net FROM `tabSales Invoice` si
        WHERE si.docstatus=1 AND si.is_return=1
          AND si.posting_date >= '2026-06-01' AND si.posting_date <= '2026-09-30'
        """, as_dict=True)[0]
    print(f"| iade fatura: {iade['c']} | net {iade['net']} |")

    # 5) Fatura düzeyinde ay bazlı kontrol: hangi ayda kaç fatura
    print("\n## HAZİRAN/TEMMUZ/EYLÜL FATURA LİSTESİ (ilk 20)")
    f = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, si.net_total, si.is_return
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1
          AND ((si.posting_date BETWEEN '2026-06-01' AND '2026-06-30')
            OR (si.posting_date BETWEEN '2026-07-01' AND '2026-07-31')
            OR (si.posting_date BETWEEN '2026-09-01' AND '2026-09-30'))
        ORDER BY si.posting_date LIMIT 20
        """, as_dict=True)
    for r in f:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:35]} | {r['net_total']:,.2f} |")
    return {}