import frappe


def execute():
    meta = frappe.get_meta("Batch")
    print("BATCH_AUTONAME|", meta.autoname)
    for b in ["AMB 0146-2026/10", "AMB 0146-2026/2026", "MMA 0001-1 -2026/243 S", "AMB 00019-20260430"]:
        r = frappe.db.sql(
            "SELECT name, item, batch_id FROM `tabBatch` WHERE name=%s", b, as_dict=True
        )
        print("ORNEK|", r)
    # rollback sonrası durum
    k = frappe.db.sql("SELECT name, item FROM `tabBatch` WHERE item='AMB 0113'", as_dict=True)
    print("AMB0113_PARTI|", k)
    s = frappe.db.sql("SELECT name FROM `tabStock Entry` WHERE name LIKE 'MAT-STE-2026-00%' ORDER BY creation DESC LIMIT 1", as_dict=True)
    print("SON_STE|", s)