import frappe


def execute():
    kod = "YMM 0012"
    print("ITEM|", frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, has_serial_no,
                  disabled, is_stock_item, shelf_life_in_days, end_of_life, creation, modified, modified_by
           FROM `tabItem` WHERE name=%s""", kod, as_dict=True))

    # Benzer adlı/kodlu kartlar (pasif/aktif çift olabilir)
    print("BENZER|", frappe.db.sql(
        """SELECT name, item_name, has_batch_no, disabled, stock_uom FROM `tabItem`
           WHERE item_name LIKE '%%ÇEKİRDEKSİZ%%' OR item_name LIKE '%%FURUTTİLİK%%'
           ORDER BY name""", as_dict=True))

    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code=%s", kod, as_dict=True))

    # SLE hareketleri — nasıl girip çıkmış
    print("SLE|", frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse, batch_no, is_cancelled
           FROM `tabStock Ledger Entry` WHERE item_code=%s
           ORDER BY posting_date, creation""", kod, as_dict=True))

    # SABB kaydı var mı
    print("SABB|", frappe.db.sql(
        """SELECT sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty, sbe.warehouse
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s ORDER BY sabb.creation""", kod, as_dict=True))

    # Parti kartları
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty, disabled, creation FROM `tabBatch` WHERE item=%s", kod, as_dict=True))

    # Dökümanlarda kullanım
    for dt, child in [("Stock Entry Detail", "Stock Entry"), ("Purchase Receipt Item", "Purchase Receipt"),
                      ("Purchase Invoice Item", "Purchase Invoice"), ("Delivery Note Item", "Delivery Note")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.posting_date, c.qty, c.uom
                FROM `tab{dt}` c JOIN `tab{child}` p ON p.name=c.parent
                WHERE c.item_code=%s ORDER BY p.posting_date DESC LIMIT 15""", kod, as_dict=True)
        print(f"DOC_{child}|", rows)

    # Stok Hareketi/Sayım ile girmiş olabilir — Stock Reconciliation Item
    reco = frappe.db.sql(
        """SELECT p.name, p.docstatus, p.posting_date, c.qty, c.warehouse
           FROM `tabStock Reconciliation Item` c JOIN `tabStock Reconciliation` p ON p.name=c.parent
           WHERE c.item_code=%s ORDER BY p.posting_date DESC LIMIT 15""", kod, as_dict=True)
    print("RECO|", reco)