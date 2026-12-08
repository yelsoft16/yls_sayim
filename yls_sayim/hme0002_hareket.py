import frappe


def execute():
    for kod in ["HME 0001", "HME 0002"]:
        print(f"=== {kod} ===")
        print("KART|", frappe.db.sql(
            "SELECT name, item_name, item_group, stock_uom, has_batch_no FROM `tabItem` WHERE name=%s",
            kod, as_dict=True))
        cnt = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code=%s", kod, as_dict=True)
        print("SLE_SAYI|", cnt)
        cnt2 = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0", kod, as_dict=True)
        print("SLE_AKTIF|", cnt2)

        rows = frappe.db.sql(
            """SELECT DATE_FORMAT(posting_date,'%%Y-%%m') ay, voucher_type, voucher_no,
                      actual_qty, qty_after_transaction, warehouse, is_cancelled
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0
               ORDER BY posting_date, creation LIMIT 200""", kod, as_dict=True)
        print("HAREKET|", len(rows))
        for r in rows:
            print("  ", r["ay"], "|", r["voucher_type"], "|", r["voucher_no"], "|",
                  r["actual_qty"], "|sonra=", r["qty_after_transaction"], "|", r["warehouse"])

        # Stock Entry satırları (tüketim/giren detayı)
        se = frappe.db.sql(
            """SELECT se.name, se.stock_entry_type, se.purpose, se.posting_date,
                      sed.s_warehouse, sed.t_warehouse, sed.qty, sed.uom,
                      sed.batch_no, se.docstatus
               FROM `tabStock Entry Detail` sed
               JOIN `tabStock Entry` se ON se.name = sed.parent
               WHERE sed.item_code = %s AND se.docstatus = 1
               ORDER BY se.posting_date, se.name LIMIT 200""", kod, as_dict=True)
        print("STE_SATIR|", len(se))
        for r in se:
            print("  S|", r["posting_date"], "|", r["name"], "|", r["stock_entry_type"], "/", r["purpose"],
                  "|qty=", r["qty"], r["uom"], "|", r["s_warehouse"] or "-", "->", r["t_warehouse"] or "-",
                  "|batch=", r["batch_no"] or "-")