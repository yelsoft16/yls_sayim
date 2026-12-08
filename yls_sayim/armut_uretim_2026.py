import frappe
from collections import defaultdict


PEAR = ["HMA 0001", "HMA 0003"]
PROD = "MMA 0001-1"


def execute():
    # 1) Armut hammaddesi üretim tüketimi (Manufacture evrakları, 2026)
    print("ARMUT_TUKETIM_2026")
    cons = frappe.db.sql(
        """
        SELECT sed.item_code, se.name, se.posting_date, sed.qty, sed.s_warehouse
        FROM `tabStock Entry Detail` sed
        JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture'
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-12-31'
          AND sed.item_code IN %(items)s
        ORDER BY se.posting_date, se.name
        """,
        {"items": tuple(PEAR)},
        as_dict=True,
    )
    for r in cons:
        print(f"TUKETIM|{r.posting_date}|{r.name}|{r.item_code}|kg={r.qty}|depo={r.s_warehouse or '-'}")

    by_item = defaultdict(float)
    for r in cons:
        by_item[r.item_code] += float(r.qty or 0)
    print(f"ARMUT_TOPLAM|{dict(by_item)}|genel_kg={sum(by_item.values())}")

    # 2) MMA 0001-1 üretim çıktısı (Manufacture, 2026)
    print("MMA0001-1_URETIM_2026")
    outs = frappe.db.sql(
        """
        SELECT sed.item_code, se.name, se.posting_date, sed.qty, sed.t_warehouse, se.work_order
        FROM `tabStock Entry Detail` sed
        JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture'
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-12-31'
          AND sed.item_code=%(item)s
        ORDER BY se.posting_date, se.name
        """,
        {"item": PROD},
        as_dict=True,
    )
    total_prod = 0.0
    for r in outs:
        total_prod += float(r.qty or 0)
        print(f"URETIM|{r.posting_date}|{r.name}|{r.item_code}|adet={r.qty}|depo={r.t_warehouse or '-'}|wo={r.work_order or '-'}")
    print(f"URETIM_TOPLAM_ADET|{total_prod}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")