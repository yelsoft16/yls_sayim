import frappe
from collections import defaultdict


BATCH = "MMA 0001-2026/238 S"
ITEM = "MMA 0001-1"


def execute():
    moves = frappe.db.sql(
        """
        SELECT sabb.voucher_type, sabb.voucher_no, sabb.creation, sabe.warehouse, sabe.qty, sabe.is_outward
        FROM `tabSerial and Batch Entry` sabe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sabe.parent
        WHERE sabe.batch_no=%(b)s AND sabb.docstatus=1
        ORDER BY sabb.creation, sabb.name, sabe.idx
        """,
        {"b": BATCH},
        as_dict=True,
    )
    print(f"HAREKET|{len(moves)}")
    total_sevk = 0.0
    for m in moves:
        if m.is_outward and m.voucher_type == "Delivery Note":
            dn = frappe.get_doc("Delivery Note", m.voucher_no)
            print(
                f"SEVK|{dn.posting_date}|{m.voucher_no}|{dn.customer}|{dn.customer_name}|adet={-m.qty}"
            )
            total_sevk += float(-m.qty)
        elif m.is_outward:
            se = frappe.db.get_value("Stock Entry", m.voucher_no, ["purpose", "posting_date"], as_dict=True) if frappe.db.exists("Stock Entry", m.voucher_no) else None
            print(f"DIGER_CIKIS|{m.voucher_no}|tip={m.voucher_type}|adet={-m.qty}|depo={m.warehouse}|{se}")
        else:
            print(f"GIRIS|{m.voucher_no}|tip={m.voucher_type}|adet={m.qty}|depo={m.warehouse}")
    print(f"SEVK_TOPLAM_ADET|{total_sevk}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")