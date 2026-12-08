import frappe


def execute():
    # HME 0002 benzeri tüm kodlar
    print("BENZER|", frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, disabled
           FROM `tabItem` WHERE name LIKE 'HME 0002%%' OR name LIKE 'YMM 0007%%' ORDER BY name""", as_dict=True))

    # Stock Entry Detail: MME 0001/0003 üretim fişlerinde hangi elma püresi kodu geçiyor?
    rows = frappe.db.sql(
        """SELECT DATE_FORMAT(se.posting_date,'%%Y-%%m') ay, sed.item_code, sed.item_name,
                  SUM(sed.qty) qty, sed.uom, COUNT(*) c,
                  GROUP_CONCAT(DISTINCT sed.batch_no SEPARATOR ' | ') batches
           FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` se ON se.name = sed.parent
           WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
             AND (sed.item_name LIKE '%%PÜRE%%' OR sed.item_code LIKE 'HME%%' OR sed.item_code LIKE 'YMM%%')
           GROUP BY ay, sed.item_code, sed.item_name, sed.uom
           ORDER BY ay, sed.item_code""", as_dict=True)
    print("URETIM_TUketim|", len(rows))
    for r in rows:
        print("  ", r["ay"], "|", r["item_code"], "|", r["item_name"], "|", r["qty"], r["uom"],
              "|satir=", r["c"], "|", (r["batches"] or "")[:60])

    # Tüm stok fişlerinde elma püresi adı geçen satırlar
    rows2 = frappe.db.sql(
        """SELECT DATE_FORMAT(se.posting_date,'%%Y-%%m') ay, sed.item_code, se.stock_entry_type,
                  sed.s_warehouse, sed.t_warehouse, SUM(sed.qty) qty, sed.uom, COUNT(*) c
           FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` se ON se.name = sed.parent
           WHERE se.docstatus = 1 AND (sed.item_name LIKE '%%ELMA PÜRE%%' OR sed.item_code IN ('HME 0002','YMM 0007'))
           GROUP BY ay, sed.item_code, se.stock_entry_type, sed.s_warehouse, sed.t_warehouse, sed.uom
           ORDER BY ay, sed.item_code""", as_dict=True)
    print("TUM_STE|", len(rows2))
    for r in rows2:
        print("  ", r["ay"], "|", r["item_code"], "|", r["stock_entry_type"], "|",
              r["s_warehouse"] or "-", "->", r["t_warehouse"] or "-", "|", r["qty"], r["uom"], "|satir=", r["c"])