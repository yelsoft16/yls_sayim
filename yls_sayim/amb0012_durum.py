import frappe


def execute():
    kod = "AMB 0012"
    # Kart bilgisi
    it = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, has_serial_no,
                  disabled, is_stock_item, creation, modified
           FROM `tabItem` WHERE name=%s""", kod, as_dict=True)
    print("ITEM|", it)

    # Benzer kod/ad kontrolü (pasif/aktif çift olabilir)
    if it:
        ad = it[0]["item_name"]
        benzer = frappe.db.sql(
            """SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
               WHERE item_name = %s OR name LIKE %s ORDER BY name""",
            (ad, "AMB 0012%"), as_dict=True)
        print("BENZER|", benzer)

    # Stok (Bin)
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s",
        kod, as_dict=True))

    # SLE hareketleri (özet)
    print("SLE_OZET|", frappe.db.sql(
        """SELECT voucher_type, COUNT(*) c, SUM(actual_qty) qty, MIN(posting_date) mn, MAX(posting_date) mx
           FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
           GROUP BY voucher_type""", kod, as_dict=True))

    # Partili SABB kaydı var mı (olmamalı)
    print("SABB|", frappe.db.sql(
        """SELECT sabb.name, sabb.voucher_no, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s LIMIT 20""", kod, as_dict=True))

    # Mevcut parti kartları
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty, disabled FROM `tabBatch` WHERE item=%s", kod, as_dict=True))

    # BOM kullanımı
    print("BOM|", frappe.db.sql(
        """SELECT bi.parent, b.item_name parent_item, bi.stock_qty, bi.stock_uom, b.docstatus
           FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code=%s ORDER BY bi.parent""", kod, as_dict=True))

    # Son hareketler (detay)
    print("SLE_SON|", frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
           FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
           ORDER BY posting_date DESC, creation DESC LIMIT 15""", kod, as_dict=True))