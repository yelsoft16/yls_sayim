import frappe

KODLAR = [("AMB 0104", "AMB 0104-20260430"), ("AMB 0118", "AMB 0118-20260430"),
          ("AMB 0119", "AMB 0119-20260430"), ("AMB 0093", "AMB 0093-20260430")]


def execute():
    print("NOW|", frappe.utils.now())
    for kod, parti in KODLAR:
        print("=" * 55)
        print("URUN|", kod)
        print("  ITEM|", frappe.db.get_value("Item", kod,
            ["has_batch_no", "create_new_batch", "disabled"], as_dict=True))
        print("  BIN|", frappe.db.sql(
            """SELECT warehouse, actual_qty, reserved_qty FROM `tabBin`
               WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True))
        print("  BATCH|", frappe.db.sql(
            """SELECT name, batch_qty, disabled FROM `tabBatch` WHERE item=%s""", kod, as_dict=True))
        print("  SABB|", frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.type_of_transaction, sbe.batch_no, sbe.qty
               FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.item_code=%s ORDER BY sabb.creation""", kod, as_dict=True))
        # taslak kontrolu
        drafts = frappe.db.sql(
            """SELECT DISTINCT p.name, p.docstatus FROM `tabStock Entry Detail` c
               JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=0""", kod, as_dict=True)
        print("  TASLAK|", drafts if drafts else "yok")

    print()
    print("== Yeni SE'ler (00741-00746) ==")
    for r in frappe.db.sql(
            """SELECT name, stock_entry_type, docstatus, owner, creation FROM `tabStock Entry`
               WHERE name BETWEEN 'MAT-STE-2026-00741' AND 'MAT-STE-2026-00746'
               ORDER BY name""", as_dict=True):
        print("  ", r)

    print()
    print("== Toplam stok değişimi kontrolü ==")
    for kod, parti in KODLAR:
        sle = frappe.db.sql(
            """SELECT COALESCE(SUM(actual_qty),0) s FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0""", kod)[0][0]
        print(f"  {kod} | SLE net: {sle}")

    print()
    print("== Parti detay ==")
    for kod, parti in KODLAR:
        print("  ", frappe.db.sql(
            """SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE name=%s""",
            parti, as_dict=True))
    print("BITTI|", frappe.utils.now())