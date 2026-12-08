import frappe
from collections import defaultdict


ITEMS = ["HMA 0001", "HMA 0003"]


def execute():
    supp = frappe.db.sql(
        """
        SELECT name, supplier_name, disabled
        FROM `tabSupplier`
        WHERE name LIKE %(a)s OR name LIKE %(b)s OR supplier_name LIKE %(a)s OR supplier_name LIKE %(b)s
        ORDER BY name
        """,
        {"a": "%ALİ UYSAL%", "b": "%ALI UYSAL%"},
        as_dict=True,
    )
    print(f"TEDARIKCI|{len(supp)}")
    for s in supp:
        print(f"SUP|{s.name}|{s.supplier_name}|disabled={s.disabled}")
    if not supp:
        print("SONUC|Aday tedarikçi bulunamadı.")
        return

    for sup_name in [s.name for s in supp]:
        pr = frappe.db.sql(
            """
            SELECT pr.name, pr.posting_date, pri.item_code, pri.stock_qty, pri.rate, pri.amount
            FROM `tabPurchase Receipt Item` pri
            JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
            WHERE pr.supplier=%(s)s AND pr.docstatus=1 AND pri.item_code IN %(i)s
            ORDER BY pr.posting_date, pr.name
            """,
            {"s": sup_name, "i": tuple(ITEMS)},
            as_dict=True,
        )
        pi = frappe.db.sql(
            """
            SELECT pi.name, pi.posting_date, pii.item_code, pii.stock_qty
            FROM `tabPurchase Invoice Item` pii
            JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pi.supplier=%(s)s AND pi.docstatus=1 AND pii.item_code IN %(i)s
            ORDER BY pi.posting_date, pi.name
            """,
            {"s": sup_name, "i": tuple(ITEMS)},
            as_dict=True,
        )
        by_item = defaultdict(float)
        print(f"TEDARIKCI:{sup_name}")
        for r in pr:
            by_item[r.item_code] += float(r.stock_qty)
            print(f"PR|{r.posting_date}|{r.name}|{r.item_code}|kg={r.stock_qty}|rate={r.rate}|amt={r.amount}")
        for it in ITEMS:
            print(f"  PR_OZET|{it}|kg={by_item.get(it,0)}")
        pi_by = defaultdict(float)
        for r in pi:
            pi_by[r.item_code] += float(r.stock_qty)
            print(f"PI|{r.posting_date}|{r.name}|{r.item_code}|kg={r.stock_qty}")
        for it in ITEMS:
            print(f"  PI_OZET|{it}|kg={pi_by.get(it,0)}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")