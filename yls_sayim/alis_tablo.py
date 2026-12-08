import frappe

START = '2026-06-01'


def execute():
    query = """
    SELECT
        parent.posting_date AS tarih,
        parent.name AS evrak_no,
        'Fatura' AS kaynak,
        parent.supplier AS party,
        child.idx AS sira,
        child.item_code,
        child.item_name,
        child.qty,
        COALESCE(child.uom, child.stock_uom) AS uom,
        child.rate,
        child.amount
    FROM `tabPurchase Invoice` parent
    INNER JOIN `tabPurchase Invoice Item` child ON child.parent = parent.name
    WHERE parent.docstatus = 1
      AND parent.posting_date >= %(start)s
    UNION ALL
    SELECT
        parent.posting_date AS tarih,
        parent.name AS evrak_no,
        'İrsaliye' AS kaynak,
        parent.supplier AS party,
        child.idx AS sira,
        child.item_code,
        child.item_name,
        child.qty,
        COALESCE(child.uom, child.stock_uom) AS uom,
        child.rate,
        child.amount
    FROM `tabPurchase Receipt` parent
    INNER JOIN `tabPurchase Receipt Item` child ON child.parent = parent.name
    WHERE parent.docstatus = 1
      AND parent.posting_date >= %(start)s
    ORDER BY tarih DESC, evrak_no DESC, sira ASC
    """
    rows = frappe.db.sql(query, {"start": START}, as_dict=True)
    print(f"1 Haziran 2026'dan itibaren satın almalar | Toplam kalem: {len(rows)}")
    print()
    print("| Tarih | Evrak No | Kaynak | İsim | Miktar | Birim | Birim Fiyat |")
    print("|---|---|---|---|---:|---|---:|")
    for r in rows:
        item_name = r.item_name or frappe.db.get_value("Item", r.item_code, "item_name") or r.item_code
        qty = r.qty if r.qty is not None else 0
        rate = r.rate if r.rate is not None else 0
        print(f"| {r.tarih} | {r.evrak_no} | {r.kaynak} | {item_name} | {qty:.2f} | {r.uom or ''} | {rate:.2f} |")

