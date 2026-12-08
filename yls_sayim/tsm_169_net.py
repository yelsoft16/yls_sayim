import frappe


def execute():
    kod = "MME 0003-2026/169/2"

    # TSM müşterileri
    musteriler = [r["name"] for r in frappe.db.sql(
        """SELECT name FROM `tabCustomer` WHERE name LIKE '%%TSM%%' OR customer_name LIKE '%%TSM%%'""",
        as_dict=True)]
    print("MUSTERILER|", musteriler)
    ph = ",".join(["%s"] * len(musteriler))

    # 169/2 partisini içeren TÜM satış irsaliyeleri + müşteri
    rows = frappe.db.sql(
        f"""SELECT DISTINCT dn.name, dn.posting_date, dn.customer, dn.customer_name, dn.docstatus,
                   sbe.qty, sbe.batch_no
            FROM `tabSerial and Batch Bundle` sabb
            JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sabb.name
            JOIN `tabDelivery Note` dn ON dn.name = sabb.voucher_no
            WHERE sabb.voucher_type='Delivery Note' AND sbe.batch_no=%s
              AND sabb.docstatus=1
            ORDER BY dn.posting_date""", kod, as_dict=True)
    print("TOPLAM_DN|", len(rows))
    tsm_toplam = 0.0
    for r in rows:
        tsm = "TSM" if r["customer"] in musteriler else ""
        if tsm:
            tsm_toplam += abs(r["qty"])
        print("  D|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|",
              (r["customer_name"] or r["customer"])[:45], "|qty=", r["qty"], "|", tsm)

    print("TSM_169_2_TOPLAM|", tsm_toplam)

    # TSM'nin tüm MME 0003 irsaliyeleri (batch dahil, SABB üzerinden)
    print("== TSM MME 0003 TÜM HAREKETLER ==")
    rows2 = frappe.db.sql(
        f"""SELECT dn.name, dn.posting_date, dn.docstatus, sbe.batch_no, sbe.qty
            FROM `tabSerial and Batch Bundle` sabb
            JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sabb.name
            JOIN `tabDelivery Note` dn ON dn.name = sabb.voucher_no
            WHERE sabb.voucher_type='Delivery Note' AND sbe.item_code='MME 0003'
              AND dn.customer IN ({ph}) AND sabb.docstatus=1
            ORDER BY dn.posting_date""", musteriler, as_dict=True)
    for r in rows2:
        print("  T|", r["posting_date"], "|", r["name"], "|batch=", r["batch_no"], "|qty=", r["qty"])

    # 00346 hangi parti?
    print("== MAT-DN-2026-00346 PARTİ ==")
    for r in frappe.db.sql(
            """SELECT sbe.batch_no, sbe.qty FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no='MAT-DN-2026-00346'""", as_dict=True):
        print("  X|", r)