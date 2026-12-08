import frappe


def execute():
    print("NOW|", frappe.utils.now())

    # 1) Kuyrukta bekleyen repost kaydı
    print("QUEUE|", frappe.db.sql(
        """SELECT name, status, item_code, warehouse, creation FROM `tabRepost Item Valuation`
           WHERE status IN ('Queued','In Progress','Failed') ORDER BY creation DESC LIMIT 10""",
        as_dict=True))

    # 2) Kuyruğu işle (yalnız 1 adet Queued var)
    try:
        from erpnext.stock.doctype.repost_item_valuation.repost_item_valuation import repost_entries
        r = repost_entries()
        print("REPOST_ENTRIES|", r)
        frappe.db.commit()
    except Exception as e:
        print("REPOST_HATA|", repr(e)[:300])
        frappe.db.rollback()

    print("BIN_AFTER_QUEUE|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))

    # 3) Hâlâ 0 ise: bakiye hesabını doğrudan yap
    if not frappe.db.sql("SELECT actual_qty FROM `tabBin` WHERE item_code='YRD 0026' AND warehouse='Yardımcı Malzeme - FURISAN'")[0][0]:
        from erpnext.stock.stock_balance import get_stock_balance
        bal = get_stock_balance("YRD 0026", "Yardımcı Malzeme - FURISAN",
                                posting_date="2026-09-30", with_valuation_rate=True)
        print("GET_STOCK_BALANCE|", bal)
        from erpnext.stock.stock_balance import repost_stock
        old = frappe.get_single_value("Stock Settings", "allow_negative_stock")
        frappe.db.set_single_value("Stock Settings", "allow_negative_stock", 1)
        res = repost_stock("YRD 0026", "Yardımcı Malzeme - FURISAN")
        frappe.db.set_single_value("Stock Settings", "allow_negative_stock", old)
        frappe.db.commit()
        print("REPOST_STOCK_RESULT|", res)
        frappe.db.commit()

    print()
    print("== SON DURUM ==")
    print("BIN26|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))
    print("SLE26|", frappe.db.sql(
        "SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry` WHERE item_code='YRD 0026' AND is_cancelled=0")[0][0])

    print()
    print("== SLE DETAY (son durum) ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, qty_after_transaction, warehouse, is_cancelled
               FROM `tabStock Ledger Entry` WHERE item_code='YRD 0026'
               ORDER BY posting_date, creation""", as_dict=True):
        print("  ", r)