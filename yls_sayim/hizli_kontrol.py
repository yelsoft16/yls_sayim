
import frappe
def execute():
    print("BIN|" + str(frappe.db.sql("SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='YRD 00010'", as_dict=True)))
    for r in frappe.db.sql("""SELECT name, posting_date, posting_time, actual_qty, incoming_rate, valuation_rate,
                                     stock_value, stock_value_difference, voucher_type, voucher_no, modified
                              FROM `tabStock Ledger Entry` WHERE item_code='YRD 00010'
                              ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 6""", as_dict=True):
        print("SLE|%s|%s %s|qty=%s|in=%s|val=%s|sv=%s|svd=%s|%s|%s|mod=%s" % (
            r.name, r.posting_date, r.posting_time, r.actual_qty, r.incoming_rate, r.valuation_rate,
            r.stock_value, r.stock_value_difference, r.voucher_type, r.voucher_no, r.modified))
    for r in frappe.db.sql("SELECT name, status, creation, error_log FROM `tabRepost Item Valuation` ORDER BY creation DESC LIMIT 5", as_dict=True):
        print("REPOST|%s|%s|%s|%s" % (r.name, r.status, r.creation, (r.error_log or "")[:80]))
    return "OK"
