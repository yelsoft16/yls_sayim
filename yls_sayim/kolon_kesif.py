
import frappe

def execute():
    for t in ("tabSerial and Batch Bundle","tabSerial and Batch Entry","tabBatch"):
        cols=[r[0] for r in frappe.db.sql("SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name=%s",(t,))]
        print("KOLON|%s|%s" % (t, ",".join(cols)))
    print("SURUM|" + str(frappe.db.sql("SELECT VERSION()")[0][0]))
    print("RECO_0111|" + str(frappe.db.sql("SELECT name, posting_date, docstatus FROM `tabStock Reconciliation` WHERE posting_date BETWEEN '2026-10-25' AND '2026-11-10' ORDER BY posting_date")))
    print("SLE_MAX|" + str(frappe.db.sql("SELECT MAX(posting_date) FROM `tabStock Ledger Entry`")))
    return "OK"
