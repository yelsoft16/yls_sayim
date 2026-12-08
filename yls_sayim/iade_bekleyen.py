import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("BIN_TUM|", frappe.db.sql("""SELECT warehouse, actual_qty, stock_value FROM tabBin
        WHERE item_code='HMA 0001' ORDER BY warehouse""", as_dict=True))
    print("IADE_DEPOLARI|", frappe.db.sql("""SELECT name, disabled FROM tabWarehouse
        WHERE name LIKE '%ade%' OR name LIKE '%Karantina%' OR name LIKE '%Hurda%'
        OR name LIKE '%Fire%' OR name LIKE '%Atık%' OR name LIKE '%ATIK%'""", as_dict=True))
    print("SLE_AKTIF_TOPLAM|", frappe.db.sql("""SELECT warehouse, SUM(actual_qty) net, COUNT(*) n
        FROM tabStock Ledger Entry WHERE item_code='HMA 0001' AND is_cancelled=0
        GROUP BY warehouse""", as_dict=True))