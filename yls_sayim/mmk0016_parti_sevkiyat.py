import frappe
from collections import defaultdict


ITEM = "MMK 0016"


def execute():
    name = frappe.db.get_value("Item", ITEM, "item_name")
    print(f"URUN|{ITEM}|{name}")

    rows = frappe.db.sql(
        """
        SELECT dn.posting_date, dn.name AS dn, dn.customer, dn.customer_name,
               sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        JOIN `tabDelivery Note` dn ON dn.name=sabb.voucher_no
        WHERE sbe.item_code=%(item)s AND sabb.docstatus=1 AND sabb.voucher_type='Delivery Note'
        ORDER BY dn.posting_date, dn.name, sbe.idx
        """,
        {"item": ITEM},
        as_dict=True,
    )
    # Batc'si olmayan sevkler (partisiz)
    plain = frappe.db.sql(
        """
        SELECT dn.posting_date, dn.name AS dn, dn.customer, dn.customer_name, dni.qty
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dn.docstatus=1
          AND (dni.serial_and_batch_bundle IS NULL OR dni.serial_and_batch_bundle='')
        ORDER BY dn.posting_date, dn.name
        """,
        {"item": ITEM},
        as_dict=True,
    )

    print(f"PARTILI_SEVK_SATIR|{len(rows)}|PARTISIZ_SEVK_SATIR|{len(plain)}")
    for r in plain:
        print(f"PARTISIZ|{r.posting_date}|{r.dn}|{r.customer}|{r.customer_name}|qty={r.qty}")
    for r in rows:
        print(
            f"SEVK|{r.posting_date}|{r.dn}|{r.customer}|{r.customer_name}|"
            f"batch={r.batch_no or '-'}|adet={abs(r.qty)}"
        )

    # Parti + müşteri bazlı toplam
    agg = defaultdict(float)
    for r in rows:
        agg[(str(r.batch_no or '-'), f"{r.customer}|{r.customer_name}")] += float(abs(r.qty))
    print("PARTI_MUSTERI_TOPLAM")
    for k, v in sorted(agg.items()):
        print(f"{k[0]}|{k[1]}|adet={v}")
    print(f"GENEL_PARTILI_TOPLAM|{sum(agg.values())}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")