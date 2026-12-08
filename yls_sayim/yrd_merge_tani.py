import frappe


def execute():
    print("VER|", frappe.__version__)
    print("NOW|", frappe.utils.now())

    print("== 1) ALLURA AILESI + YRD 0026/0037 ==")
    for r in frappe.db.sql("""SELECT name, item_name, has_batch_no, disabled, is_stock_item, creation
                              FROM `tabItem`
                              WHERE item_name LIKE '%ALLURA%' OR name IN ('YRD 0037','YRD 0026')
                              ORDER BY name""", as_dict=True):
        print("  ", r)

    print("== 2) YRD PARTI TAKIBI PATERNI ==")
    n = frappe.db.sql("SELECT COUNT(*) c FROM `tabItem` WHERE name LIKE 'YRD %'")[0][0]
    n1 = frappe.db.sql("SELECT COUNT(*) c FROM `tabItem` WHERE name LIKE 'YRD %' AND has_batch_no=1")[0][0]
    print("  YRD toplam:", n, "| partili:", n1)

    print("== 3) MAMULLER ==")
    for r in frappe.db.sql("""SELECT name, item_name, disabled, is_stock_item FROM `tabItem`
                              WHERE name IN ('MMD 0013','MMD 0020','MMD 0027')""", as_dict=True):
        print("  ", r)

    print("== 4) BOM LISTESI ==")
    for r in frappe.db.sql("""SELECT name, item, docstatus, is_active, is_default, base_qty, creation, modified
                              FROM `tabBOM` WHERE item IN ('MMD 0013','MMD 0020','MMD 0027')
                              ORDER BY item, creation""", as_dict=True):
        print("  ", r)

    print("== 5) BOM SATIRLARI (ilgili BOM'lar) ==")
    for r in frappe.db.sql("""SELECT bi.parent, bi.item_code, bi.qty, bi.uom FROM `tabBOM Item` bi
                              WHERE bi.parent LIKE 'BOM-MMD 0013%' OR bi.parent LIKE 'BOM-MMD 0020%'
                                 OR bi.parent LIKE 'BOM-MMD 0027%'
                              ORDER BY bi.parent, bi.idx""", as_dict=True):
        print("  ", r)

    print("== 6) WORK ORDER ==")
    for r in frappe.db.sql("""SELECT name, production_item, status, qty, produced_qty, docstatus, creation
                              FROM `tabWork Order` WHERE production_item IN ('MMD 0013','MMD 0020','MMD 0027')
                              ORDER BY creation DESC LIMIT 25""", as_dict=True):
        print("  ", r)

    print("== 7) BIN (tum satirlar) ==")
    for r in frappe.db.sql("""SELECT name, item_code, warehouse, actual_qty, valuation_rate FROM `tabBin`
                              WHERE item_code IN ('YRD 0037','YRD 0026')""", as_dict=True):
        print("  ", r)

    print("== 8) ITEM PRICE ==")
    for r in frappe.db.sql("""SELECT name, item_code, price_list, price_list_rate FROM `tabItem Price`
                              WHERE item_code IN ('YRD 0037','YRD 0026')""", as_dict=True):
        print("  ", r)

    print("== 9) ITEM CHILD TABLOLARI ==")
    for t in ["Item Default", "Item Tax", "Item Barcode", "Item Supplier", "Item Alternative",
              "Item Reorder", "Item Manufacturer", "Item Customer Detail"]:
        try:
            rows = frappe.db.sql(
                f"SELECT parent FROM `tab{t}` WHERE parent IN ('YRD 0037','YRD 0026') LIMIT 5", as_dict=True)
            print(f"  {t}|", [x["parent"] for x in rows])
        except Exception as e:
            print(f"  {t}| yok/hata:", repr(e)[:70])

    print("== 10) LINK ALANLARI (fieldtype kontrolu) ==")
    for r in frappe.db.sql("""SELECT parent, fieldname, fieldtype, options FROM `tabDocField`
                              WHERE fieldname IN ('item_code','item','batch_no')
                                AND parent IN ('Serial and Batch Entry','Serial and Batch Bundle','Stock Ledger Entry',
                                               'Batch','BOM Item','Stock Entry Detail','Stock Reconciliation Item','Bin')
                              ORDER BY parent, fieldname""", as_dict=True):
        print("  ", r)

    print("== 11) SILINEN ITEMLER (merge izi) ==")
    for r in frappe.db.sql("""SELECT deleted_name, creation, owner FROM `tabDeleted Document`
                              WHERE deleted_doctype='Item' ORDER BY creation DESC LIMIT 30""", as_dict=True):
        print("  ", r)

    print("== 12) ITEM VERSIONS ==")
    for r in frappe.db.sql("""SELECT name, docname, creation, owner FROM `tabVersion`
                              WHERE ref_doctype='Item' AND docname IN ('YRD 0037','YRD 0026')
                              ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("  ", r)

    print("== 13) BATCH ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, manufacturing_date, expiry_date, creation
                              FROM `tabBatch` WHERE item IN ('YRD 0037','YRD 0026')""", as_dict=True):
        print("  ", r)

    print("== 14) DIGER BELGELER ==")
    for dt, child in [("Material Request", "Material Request Item"), ("Work Order", "Work Order Item"),
                      ("Stock Reservation Entry", "Stock Reservation Entry"),
                      ("Production Plan", "Production Plan Item")]:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code IN ('YRD 0037','YRD 0026') LIMIT 10""", as_dict=True)
            print(f"  {dt}|", [(x["name"], x["docstatus"]) for x in rows])
        except Exception as e:
            print(f"  {dt}| hata:", repr(e)[:70])

    print("== 15) YRD 0026 HAREKET KONTROLU ==")
    print("  SLE:", frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code='YRD 0026'")[0][0],
          "| STE:", frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Entry Detail` WHERE item_code='YRD 0026'")[0][0])

    print("== 16) YORUMLAR ==")
    rows = frappe.db.sql("""SELECT creation, owner, reference_doctype, reference_name, LEFT(content,120) c
                            FROM `tabComment` WHERE content LIKE '%YRD 0037%' OR content LIKE '%YRD 0026%'
                            ORDER BY creation DESC LIMIT 20""", as_dict=True)
    print("  adet:", len(rows))
    for r in rows:
        print("  ", r)