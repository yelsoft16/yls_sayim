import frappe


def execute():
    # Müşteri adı
    for code in ["AE 0007-1"]:
        r = frappe.db.sql(
            "SELECT name, customer_name, disabled FROM `tabCustomer` WHERE name=%s", code, as_dict=True
        )
        print("CUST|", r)

    BATCH = "MMA 0001-2026/239 S"
    # Onaylı SLE hareketleri
    sle = frappe.db.sql(
        """SELECT sle.voucher_type vt, sle.voucher_no vn, sle.actual_qty aq,
                  sle.posting_date pd, sle.batch_no, sle.warehouse, sle.is_cancelled
           FROM `tabStock Ledger Entry` sle
           WHERE sle.batch_no=%s
           ORDER BY sle.posting_date, sle.posting_time, sle.creation""",
        BATCH,
        as_dict=True,
    )
    print("SLE_TOPLAM|", len(sle))
    toplam = 0
    for s in sle:
        toplam += s.aq or 0
        print("SLE|", s.vt, "|", s.vn, "|aq=", s.aq, "|", s.pd, "|canc=", s.is_cancelled)
    print("SLE_TOPLAM_MIKTAR|", toplam)