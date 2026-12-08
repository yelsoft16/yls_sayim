import frappe
from collections import defaultdict


SUP = "MB 0006"
ITEMS = ["HMA 0001", "HMA 0003"]


def execute():
    # Purchase Receipt (fiziksel giriş)
    pr = frappe.db.sql(
        """
        SELECT pr.name, pr.supplier, pr.posting_date, pr.docstatus, pri.item_code,
               pri.qty, pri.stock_qty, pri.rate, pri.amount
        FROM `tabPurchase Receipt Item` pri
        JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pr.supplier=%(s)s AND pr.docstatus=1 AND pri.item_code IN %(i)s
        ORDER BY pr.posting_date, pr.name
        """,
        {"s": SUP, "i": tuple(ITEMS)},
        as_dict=True,
    )
    print(f"ALIS_IRSALIYE_SATIR|{len(pr)}")
    by_item = defaultdict(float)
    by_doc = defaultdict(float)
    for r in pr:
        by_item[r.item_code] += float(r.stock_qty)
        by_doc[r.name] += float(r.stock_qty)
        print(f"PR|{r.posting_date}|{r.name}|{r.item_code}|qty={r.stock_qty}|rate={r.rate}|amt={r.amount}")
    print(f"IRSALIYE_EVRAK_SAYISI|{len(by_doc)}")
    for it in ITEMS:
        print(f"PR_OZET|{it}|toplam_kg={by_item.get(it, 0)}")

    # Purchase Invoice (faturalı giriş)
    pi = frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pi.docstatus, pii.item_code, pii.qty, pii.stock_qty
        FROM `tabPurchase Invoice Item` pii
        JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.supplier=%(s)s AND pi.docstatus=1 AND pii.item_code IN %(i)s
        ORDER BY pi.posting_date, pi.name
        """,
        {"s": SUP, "i": tuple(ITEMS)},
        as_dict=True,
    )
    pi_by = defaultdict(float)
    for r in pi:
        pi_by[r.item_code] += float(r.stock_qty)
        print(f"PI|{r.posting_date}|{r.name}|{r.item_code}|qty={r.stock_qty}")
    for it in ITEMS:
        print(f"PI_OZET|{it}|toplam_kg={pi_by.get(it, 0)}")
    print(f"PI_GENEL|toplam_kg={sum(pi_by.values())}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")