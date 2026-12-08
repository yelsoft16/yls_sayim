import frappe


def execute():
    # Adında ARMUT geçen TÜM fatura satırları (hangi item koduyla girilmişse)
    like = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_name LIKE '%ARMUT%'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"## ADINDA ARMUT GEÇEN FATURA SATIRLARI: {len(like)}")
    for r in like:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")

    # 5/1 teneke alımları genel: Sarten'den gelen 'TENEKE KUTU 5/1' satırlarını özetle (kod + ad çeşitliliği)
    gruplar = frappe.db.sql(
        """
        SELECT pii.item_code, pii.item_name, COUNT(*) satir, MAX(pi.posting_date) son_tarih,
               SUM(pii.stock_qty) miktar
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_name LIKE '%TENEKE KUTU 5/1%'
        GROUP BY pii.item_code, pii.item_name
        ORDER BY pii.item_name
        """,
        as_dict=True,
    )
    print("\n## TÜM 'TENEKE KUTU 5/1' FATURA KALEMLERİ (kod/ad çeşitleri)")
    for g in gruplar:
        print(f"| {g['item_code']} | {g['item_name']} | satır={g['satir']} | son={g['son_tarih']} | miktar={float(g['miktar'] or 0):,.0f} |")
    return {"armut_satir": len(like), "teneke_kalem": len(gruplar)}