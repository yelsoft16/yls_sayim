import frappe


def execute():
    # 1) Müşteri arama: TSM
    print("== MÜŞTERİ ARAMA ==")
    for r in frappe.db.sql(
            """SELECT name, customer_name, disabled FROM `tabCustomer`
               WHERE name LIKE '%%TSM%%' OR customer_name LIKE '%%TSM%%' ORDER BY name""", as_dict=True):
        print("  C|", r["name"], "|", r["customer_name"], "|disabled=", r["disabled"])

    # 2) MME 0003 169/2 parti kartları
    print("== PARTİ KARTLARI (169/2) ==")
    for r in frappe.db.sql(
            """SELECT name, batch_qty, creation FROM `tabBatch`
               WHERE item='MME 0003' AND name LIKE '%%169/2%%' ORDER BY name""", as_dict=True):
        print("  B|", r["name"], "|qty=", r["batch_qty"], "|cr=", r["creation"])

    # 3) TSM müşterili irsaliyelerde MME 0003 169/2
    print("== İRSALİYE SATIRLARI ==")
    rows = frappe.db.sql(
        """SELECT dn.name, dn.posting_date, dn.customer, dn.customer_name, dn.docstatus,
                  dni.qty, dni.batch_no
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code = 'MME 0003'
             AND (dn.customer LIKE '%%TSM%%' OR dn.customer_name LIKE '%%TSM%%')
           ORDER BY dn.posting_date""", as_dict=True)
    for r in rows:
        print("  D|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|",
              r["customer_name"] or r["customer"], "|qty=", r["qty"], "|batch=", r["batch_no"] or "-")

    # 4) TSM'ye giden tüm MME 0003 (parti kırılımlı özet, onaylı)
    print("== TSM → MME 0003 ÖZET (onaylı) ==")
    ozet = frappe.db.sql(
        """SELECT dni.batch_no, SUM(dni.qty) qty, COUNT(DISTINCT dn.name) evrak,
                  MIN(dn.posting_date) mn, MAX(dn.posting_date) mx
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code = 'MME 0003' AND dn.docstatus = 1
             AND (dn.customer LIKE '%%TSM%%' OR dn.customer_name LIKE '%%TSM%%')
           GROUP BY dni.batch_no ORDER BY dni.batch_no""", as_dict=True)
    for r in ozet:
        print("  O|", r["batch_no"] or "(partisiz)", "|qty=", r["qty"], "|evrak=", r["evrak"], "|", r["mn"], "→", r["mx"])

    # 5) Farklı bundle yapısı olabilir — SABB üzerinden de bak
    print("== SABB KONTROL (TSM + MME 0003) ==")
    sab = frappe.db.sql(
        """SELECT DISTINCT sabb.voucher_no, sabb.voucher_type, sabb.docstatus, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent = sabb.name
           WHERE sbe.item_code='MME 0003' AND sbe.batch_no LIKE '%%169/2%%'
           ORDER BY sabb.voucher_no""", as_dict=True)
    for r in sab:
        print("  S|", r["voucher_no"], "|", r["voucher_type"], "|ds=", r["docstatus"],
              "|batch=", r["batch_no"], "|qty=", r["qty"])