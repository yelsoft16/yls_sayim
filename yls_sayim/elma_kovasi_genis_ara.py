import frappe


def execute():
    # ELMA KOVA / BASKILI geçen tüm fatura satırları (kod/ad bağımsız) + irsaliye kontrolü
    for etiket, like in [("ELMA KOVA", "%ELMA KOVA%"), ("BASKILI", "%BASKILI%"), ("KOVA 15/1", "%KOVA 15/1%")]:
        rows = frappe.db.sql(
            """
            SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
                   pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
                   pii.base_rate, pii.base_net_amount
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE pii.item_name LIKE %(like)s
            ORDER BY pi.posting_date DESC
            """,
            {"like": like},
            as_dict=True,
        )
        print(f"## ADINDA '{etiket}' GEÇEN FATURA SATIRLARI: {len(rows)}")
        for r in rows[:25]:
            print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")
        print()

    # İrsaliyelerde AMB 0087
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_code = 'AMB 0087' OR pri.item_name LIKE '%BASKILI%ELMA%'
        ORDER BY pr.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"## İRSALİYE (AMB 0087 / BASKILI ELMA): {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['irsaliye']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} |")
    return {}