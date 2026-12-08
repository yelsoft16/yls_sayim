import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== A) DN-00360 VERSİYONLARI ==")
    for r in frappe.db.sql(
            """SELECT name, creation, owner FROM `tabVersion`
               WHERE ref_doctype='Delivery Note' AND docname='MAT-DN-2026-00360'
               ORDER BY creation""", as_dict=True):
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        print("  V|", r["creation"], "|", r["owner"], "|", data[:600].replace("\n", " "))

    print()
    print("== B) DN-00360 SLE (her statü) ==")
    for r in frappe.db.sql(
            """SELECT name, posting_date, actual_qty, qty_after_transaction, is_cancelled, warehouse
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND voucher_no LIKE 'MAT-DN-2026-00360%%'
               ORDER BY creation""", kod, as_dict=True):
        print("  S|", r["name"], "|", r["posting_date"], "|q=", r["actual_qty"], "|sonra=",
              r["qty_after_transaction"], "|iptal=", r["is_cancelled"], "|", r["warehouse"])

    print()
    print("== C) DN-00360 TÜM KALEMLER ==")
    for r in frappe.db.sql(
            """SELECT item_code, item_name, qty, batch_no FROM `tabDelivery Note Item`
               WHERE parent='MAT-DN-2026-00360' ORDER BY idx""", as_dict=True):
        print("  I|", r["item_code"], "|", (r["item_name"] or "")[:45], "|qty=", r["qty"], "|b=", r["batch_no"])

    print()
    print("== D) DN-00360 SABB ==")
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.docstatus, sbe.batch_no, sbe.qty
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no='MAT-DN-2026-00360'""", as_dict=True):
        print("  B|", r["name"], "|ds=", r["docstatus"], "|", r["batch_no"], "|qty=", r["qty"])

    print()
    print("== E) DN-00537 + SINV-00615 VERSİYON/SLE ==")
    for doc, dt in [("MAT-DN-2026-00537", "Delivery Note"), ("ACC-SINV-2026-00615", "Sales Invoice")]:
        for r in frappe.db.sql(
                """SELECT name, creation, owner FROM `tabVersion`
                   WHERE ref_doctype=%s AND docname=%s ORDER BY creation""", (dt, doc), as_dict=True):
            data = frappe.db.get_value("Version", r["name"], "data") or ""
            print(f"  V[{doc}]|", r["creation"], "|", r["owner"], "|", data[:400].replace("\n", " "))
    for r in frappe.db.sql(
            """SELECT voucher_no, posting_date, actual_qty, qty_after_transaction, is_cancelled
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND voucher_no IN ('MAT-DN-2026-00537','MAT-DN-2026-00537-1')
               ORDER BY creation""", kod, as_dict=True):
        print("  S537|", r)

    print()
    print("== F) TÜM DN'LERİN SLE ÇİFT KONTROLÜ (MMŞ 0008) ==")
    rows = frappe.db.sql(
        """SELECT voucher_no, COUNT(*) c, SUM(actual_qty) net FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND voucher_type='Delivery Note' AND is_cancelled=0
           GROUP BY voucher_no HAVING c > 1""", kod, as_dict=True)
    print("ÇİFT_SLE|", rows)

    print()
    print("== G) VERSİYON: EYLÜL'DE DEĞİŞEN MMŞ 0008 BAĞLANTILI DN'LER ==")
    for r in frappe.db.sql(
            """SELECT DISTINCT docname FROM `tabVersion`
               WHERE ref_doctype='Delivery Note' AND creation >= '2026-09-20'
               ORDER BY docname""", as_dict=True):
        dn = r["docname"]
        items = frappe.db.sql(
            """SELECT item_code, qty FROM `tabDelivery Note Item` WHERE parent=%s""", dn, as_dict=True)
        kodlar = [x["item_code"] for x in items]
        if any("MM" in (k or "") for k in kodlar):
            print("  DN|", dn, "|", [(x["item_code"], x["qty"]) for x in items])

    print()
    print("== H) 6226 NEREDEN GELİYOR OLABİLİR: BÜTÜN MMŞ 0008 DN'LERİ TOPLAMI vs 26044-19818 ==")
    print("  beklenti_tutarsizligi| 26044 - 19818 = ", 26044 - 19818)
    print("  sistem| 26044 - 19379 = ", 26044 - 19379)