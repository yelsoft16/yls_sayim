import frappe

RETURNS = ["MAT-PRE-2026-00140", "MAT-PRE-2026-00148", "MAT-PRE-2026-00151",
           "MAT-PRE-2026-00183", "MAT-PRE-2026-00184", "MAT-PRE-2026-00206",
           "MAT-PRE-2026-00215", "MAT-PRE-2026-00217", "MAT-PRE-2026-00218",
           "MAT-PRE-2026-00220"]


def execute():
    print("NOW|", frappe.utils.now())
    ph = ",".join(["%s"] * len(RETURNS))
    print("PI_BAGLANTI|", frappe.db.sql(f"""SELECT name, parent, purchase_receipt FROM `tabPurchase Invoice Item`
        WHERE purchase_receipt IN ({ph})""", RETURNS, as_dict=True))
    print("GL_SAYI|", frappe.db.sql(f"""SELECT voucher_no, COUNT(*) n FROM `tabGL Entry`
        WHERE voucher_no IN ({ph}) AND is_cancelled=0 GROUP BY voucher_no""", RETURNS, as_dict=True))
    print("SLE_SAYI|", frappe.db.sql(f"""SELECT voucher_no, COUNT(*) n, SUM(actual_qty) q FROM `tabStock Ledger Entry`
        WHERE voucher_no IN ({ph}) AND is_cancelled=0 GROUP BY voucher_no""", RETURNS, as_dict=True))
    print("SABB_DURUM|", frappe.db.sql(f"""SELECT voucher_no, name, docstatus FROM `tabSerial and Batch Bundle`
        WHERE voucher_no IN ({ph})""", RETURNS, as_dict=True))
    print("BATCH_BAKIYE|", frappe.db.sql("""SELECT name, batch_qty FROM tabBatch WHERE item='HMA 0001'
        AND name IN ('HMA 0001-2026/1','HMA 0001-2026/2','HMA 0001-2026/4','HMA 0001-2026/7',
        'HMA 0001-2026/9','HMA 0001-2026/10','HMA 0001-2026/11') ORDER BY name""", as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])