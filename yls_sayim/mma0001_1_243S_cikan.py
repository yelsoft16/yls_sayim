import frappe
from collections import defaultdict


def execute():
    B = "MMA 0001-1 -2026/243 S"
    # 1) Parti kartı güncel
    b = frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE name=%s", B, as_dict=True)
    print("BATCH|", b)

    # 2) Tüm bundle hareketleri (güncel)
    rows = frappe.db.sql(
        """
        SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.qty, sbe.is_outward, sabb.creation
        FROM `tabSerial and Batch Bundle` sabb
        JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
        WHERE sbe.batch_no=%s
        ORDER BY sabb.creation
        """,
        B,
        as_dict=True,
    )
    print("BUNDLE_HAREKET|", len(rows))
    giren = 0.0
    cikan = 0.0
    for r in rows:
        if r.qty > 0:
            giren += r.qty
        else:
            cikan += -r.qty
        print("MOVE|", r.vt, "|", r.vn, "|q=", r.qty, "|dış=", r.is_outward, "|", r.creation)
    print("BUNDLE_GIREN|", giren, "|BUNDLE_CIKAN|", cikan)

    # 3) Bu partinin bağlı olduğu evrakların durumu (DN iptal/amend mi?)
    dns = set()
    for r in rows:
        if r.vt == "Delivery Note" and r.vn:
            dns.add(r.vn)
    for dn in sorted(dns):
        st = frappe.db.sql(
            """SELECT name, docstatus, customer_name, posting_date, amended_from, is_return
               FROM `tabDelivery Note` WHERE name=%s""",
            dn,
            as_dict=True,
        )
        print("DN_DURUM|", st)

    # 4) MMA 0001-1 item-level SLE in/out
    sle = frappe.db.sql(
        """SELECT voucher_type, voucher_no, actual_qty, posting_date
           FROM `tabStock Ledger Entry`
           WHERE item_code='MMA 0001-1' AND is_cancelled=0
           ORDER BY posting_date, creation""",
        as_dict=True,
    )
    g = sum(r.actual_qty for r in sle if r.actual_qty > 0)
    c = sum(-r.actual_qty for r in sle if r.actual_qty < 0)
    print("ITEM_GIREN|", g, "|ITEM_CIKAN|", c)
    for r in sle:
        print("SLE|", r.voucher_type, "|", r.voucher_no, "|aq=", r.actual_qty, "|", r.posting_date)