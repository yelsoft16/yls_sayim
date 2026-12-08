import frappe
from collections import defaultdict


BATCH = "MMŞ 0001-2026/210 CK"
ITEM = "MMŞ 0001"


def execute():
    # Bu partiden çıkan tüm hareketler (bundle üzerinden)
    moves = frappe.db.sql(
        """
        SELECT sabb.voucher_type, sabb.voucher_no, sabb.creation AS b_creation,
               sabe.warehouse, sabe.qty, sabe.is_outward
        FROM `tabSerial and Batch Entry` sabe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sabe.parent
        WHERE sabe.batch_no=%(batch)s AND sabb.docstatus=1
        ORDER BY sabb.creation, sabb.name, sabe.idx
        """,
        {"batch": BATCH},
        as_dict=True,
    )
    print(f"HAREKET_SAYISI|{len(moves)}")
    for m in moves:
        print(
            f"MOV|{m.b_creation}|{m.voucher_type}|{m.voucher_no}|depo={m.warehouse}|qty={m.qty}|outward={m.is_outward}"
        )

    # 288 adetlik DN'ler
    print("288_ADET_SEVKLER")
    rows = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer, dn.customer_name, dni.qty
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dni.qty=288 AND dn.docstatus=1
        ORDER BY dn.posting_date, dn.name
        """,
        {"item": ITEM},
        as_dict=True,
    )
    for r in rows:
        print(f"288|{r.posting_date}|{r.name}|{r.customer}|{r.customer_name}|{r.qty}")

    # Müşteri bazında 288 adet sevk sayısı (tekrar kontrolü)
    counter = defaultdict(list)
    for r in rows:
        counter[r.customer_name].append((r.posting_date, r.name))
    print("MUSTERI_288_SAYISI")
    for k, v in counter.items():
        print(f"MC|{k}|adet={len(v)}|{v}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")