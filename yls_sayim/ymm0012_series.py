import frappe


def execute():
    # Item side: batch_number_series ve ilgili alanlar
    rows = frappe.db.sql(
        """SELECT name, item_name, has_batch_no, batch_number_series,
                  create_new_batch, disabled, stock_uom
           FROM `tabItem`
           WHERE name IN ('YMM 0012','YMM 0015','YMM 0013','YMM 0007','AMB 0012','AMB 0074')
              OR item_name LIKE '%%ÇEKİRDEKSİZ%%'""", as_dict=True)
    for r in rows:
        print("ITEM|", r["name"], "|", r["item_name"], "|has_batch=", r["has_batch_no"],
              "|series=", repr(r["batch_number_series"]), "|create_new=", r["create_new_batch"],
              "|disabled=", r["disabled"])

    # Stock Settings batch naming
    ss = frappe.db.get_single_value("Stock Settings", "batch_naming_series") if frappe.db.has_column("Stock Settings", "batch_naming_series") else "N/A"
    print("STOCK_SETTINGS_SERIES|", ss)

    # Batch doctype autoname kontrolü için mevcut batch adlarının deseni
    bs = frappe.db.sql(
        """SELECT item, name, batch_id FROM `tabBatch`
           WHERE item LIKE 'YMM%%' OR item LIKE 'AMB%%' ORDER BY creation DESC LIMIT 40""",
        as_dict=True)
    for b in bs:
        print("BATCH|", b["item"], "|name=", b["name"], "|batch_id=", b["batch_id"])