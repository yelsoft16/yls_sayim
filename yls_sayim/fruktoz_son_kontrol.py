import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) SE 00737 (fruktoz girişi) ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, modified, modified_by, amended_from, total_incoming_value
               FROM `tabStock Entry` WHERE name='MAT-STE-2026-00737'""", as_dict=True):
        print("  ", r)
    for it in frappe.db.sql(
            """SELECT item_code, qty, basic_rate, amount FROM `tabStock Entry Detail`
               WHERE parent='MAT-STE-2026-00737'""", as_dict=True):
        print("  IT|", it)
    print("  AMENDED_TO|", frappe.db.sql(
        "SELECT name, docstatus FROM `tabStock Entry` WHERE amended_from='MAT-STE-2026-00737'", as_dict=True))

    print("== 2) YHM 0004 stok ==")
    print("  ", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate FROM `tabBin`
           WHERE item_code='YHM 0004' AND actual_qty != 0""", as_dict=True))

    print("== 3) Bugün (>=11:00) YHM 0004 işlemi ==")
    for dt, ctb in [("Stock Entry", "Stock Entry Detail"),
                    ("Stock Reconciliation", "Stock Reconciliation Item")]:
        rows = frappe.db.sql(
            f"""SELECT DISTINCT p.name, p.docstatus, p.modified FROM `tab{ctb}` c
                JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='YHM 0004' AND p.modified >= '2026-10-02 11:00:00'""", as_dict=True)
        print(f"  {dt}|", rows)

    print("== 4) BOM durum ==")
    print("  durum|", frappe.db.sql(
        """SELECT b.docstatus, COUNT(DISTINCT bi.parent) nb, COUNT(*) ns
           FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code='YHM 0004' GROUP BY b.docstatus""", as_dict=True))
    print("  fiyat_dagilim|", frappe.db.sql(
        """SELECT ROUND(bi.rate,2) rate, COUNT(*) n FROM `tabBOM Item` bi
           JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code='YHM 0004' AND b.docstatus=1
           GROUP BY ROUND(bi.rate,2) ORDER BY n DESC""", as_dict=True))
    print("  n8009|", frappe.db.sql(
        """SELECT COUNT(*) nsatir, COUNT(DISTINCT bi.parent) nbom FROM `tabBOM Item` bi
           JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code='YHM 0004' AND b.docstatus=1 AND ABS(bi.rate-8009)<0.5""", as_dict=True))
    print("  0019-002|", frappe.db.sql(
        """SELECT bi.qty, bi.rate, bi.amount FROM `tabBOM Item` bi
           WHERE bi.parent='BOM-YMM 0019-002' AND bi.item_code='YHM 0004'""", as_dict=True))
    print("  0019-002 BOM|", frappe.db.sql(
        """SELECT raw_material_cost, total_cost FROM `tabBOM` WHERE name='BOM-YMM 0019-002'""", as_dict=True))
    print("DONE|", frappe.utils.now())