import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("SRE_TOPLAM|", frappe.db.sql("""SELECT status, COUNT(*) n, SUM(reserved_qty) rez,
        SUM(delivered_qty) teslim FROM `tabStock Reservation Entry`
        WHERE item_code='MMA 0001-1' GROUP BY status""", as_dict=True))
    print("SRE_ORNEK|", frappe.db.sql("""SELECT name, voucher_type, voucher_no, warehouse,
        reserved_qty, delivered_qty, available_qty, status
        FROM `tabStock Reservation Entry` WHERE item_code='MMA 0001-1'
        ORDER BY reserved_qty DESC LIMIT 8""", as_dict=True))
    print("AYAR|", frappe.db.get_single_value("Stock Settings", "enable_stock_reservation"))