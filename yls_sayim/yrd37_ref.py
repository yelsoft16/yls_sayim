import frappe


def execute():
    print("NOW|", frappe.utils.now())
    kod = "YRD 0037"

    print("== 1) BOM KULLANIMI ==")
    rows = frappe.db.sql(
        """SELECT bi.parent, bi.qty, b.docstatus, b.is_active, b.item AS mamul
           FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code=%s ORDER BY bi.parent""", kod, as_dict=True)
    print("  BOM_SATIR|", len(rows))
    for r in rows:
        print("   ", r["parent"], "|mamul=", r["mamul"], "|qty=", r["qty"], "|ds=", r["docstatus"],
              "|aktif=", r["is_active"])

    print()
    print("== 2) DİĞER DOKÜMANLAR ==")
    for dt, child in [("Purchase Order", "Purchase Order Item"), ("Material Request", "Material Request Item"),
                      ("Sales Order", "Sales Order Item"), ("BOM", "BOM Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.creation FROM `tab{child}` c
                JOIN `tab{dt}` p ON p.name=c.parent WHERE c.item_code=%s
                ORDER BY p.creation DESC LIMIT 15""", kod, as_dict=True)
        print(f"  {dt}|", len(rows))
        for r in rows:
            print("   ", r["creation"], "|", r["name"], "|ds=", r["docstatus"])

    print()
    print("== 3) YRD 0026 TÜM REFERANSLAR ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Purchase Invoice", "Purchase Invoice Item"), ("Delivery Note", "Delivery Note Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"), ("BOM", "BOM Item")]:
        rows = frappe.db.sql(
            f"SELECT p.name FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent WHERE c.item_code='YRD 0026' LIMIT 10",
            as_dict=True)
        print(f"  {dt}|", [x["name"] for x in rows])

    print()
    print("== 4) İKİ KARTIN KARŞILAŞTIRMASI ==")
    for k in ["YRD 0037", "YRD 0026"]:
        d = frappe.get_doc("Item", k)
        print(f"  {k}| uom={d.stock_uom} | hb={d.has_batch_no} | grp={d.item_group}")
        print("      desc:", (d.description or "")[:60])
        ro = frappe.db.sql("SELECT warehouse, warehouse_reorder_level, warehouse_reorder_qty FROM `tabItem Reorder` WHERE parent=%s", k, as_dict=True)
        print("      reorder:", ro)

    print()
    print("== 5) YRD 0037'nin TÜM STOK HAREKETLERİNİN BELGE DETAYI ==")
    for r in frappe.db.sql(
            """SELECT c.parent, p.docstatus, p.stock_entry_type, p.posting_date, c.qty, c.s_warehouse, c.t_warehouse, p.owner
               FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        print("  ", r["posting_date"], "|", r["parent"], "|ds=", r["docstatus"], "|", r["stock_entry_type"],
              "|qty=", r["qty"], "|", r["s_warehouse"], "->", r["t_warehouse"])