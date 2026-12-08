import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== ARMUT KALEMLERI ==")
    for i in frappe.db.sql("""SELECT name, item_name, stock_uom, item_group, disabled, has_batch_no
        FROM tabItem WHERE item_name LIKE '%ARMUT%' OR name LIKE '%ARMUT%' ORDER BY name""", as_dict=True):
        print("ITEM|", dict(i))
    print("== HAREKET OZETI (kalem x fis tipi) ==")
    for r in frappe.db.sql("""SELECT sle.item_code, sle.voucher_type, COUNT(*) n,
        SUM(sle.actual_qty) net, MIN(sle.posting_date) ilk, MAX(sle.posting_date) son
        FROM `tabStock Ledger Entry` sle
        WHERE sle.is_cancelled=0 AND (sle.item_code LIKE '%ARMUT%' OR sle.item_code IN (
            SELECT name FROM tabItem WHERE item_name LIKE '%ARMUT%'))
        GROUP BY sle.item_code, sle.voucher_type ORDER BY sle.item_code""", as_dict=True):
        print("MV|", dict(r))
    print("DONE|", frappe.utils.now())