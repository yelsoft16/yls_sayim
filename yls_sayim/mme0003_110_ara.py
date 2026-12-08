import frappe


def execute():
    print("ITEMS|", frappe.db.sql(
        "SELECT name, item_name, disabled, has_batch_no FROM `tabItem` WHERE name LIKE 'MME 0003%%'",
        as_dict=True))
    print("BINLER|", frappe.db.sql(
        "SELECT item_code, warehouse, actual_qty FROM `tabBin` WHERE item_code LIKE 'MME 0003%%' AND actual_qty!=0",
        as_dict=True))

    # 110 rakamı geçen hareketler
    print("SLE_110|", frappe.db.sql(
        """SELECT voucher_type, voucher_no, actual_qty, posting_date FROM `tabStock Ledger Entry`
           WHERE item_code LIKE 'MME 0003%%' AND ABS(actual_qty)=110""", as_dict=True))
    print("SABB_110|", frappe.db.sql(
        """SELECT sbe.batch_no, sbe.qty, sabb.voucher_no FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.item_code LIKE 'MME 0003%%' AND ABS(sbe.qty)=110""", as_dict=True))
    print("DN_110|", frappe.db.sql(
        """SELECT parent, qty, posting_date FROM `tabDelivery Note Item`
           WHERE item_code LIKE 'MME 0003%%' AND ABS(qty)=110""", as_dict=True))

    # 1331 toplamı veren kombinasyon var mı: parti toplamları
    p = frappe.db.sql(
        """SELECT name, batch_qty FROM `tabBatch` WHERE item LIKE 'MME 0003%%' AND batch_qty!=0""",
        as_dict=True)
    print("POZITIF_PARTILER|", p)
    print("TOPLAM|", sum(x.batch_qty for x in p))