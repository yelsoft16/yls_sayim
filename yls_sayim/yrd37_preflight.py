import frappe
import json

def execute():
    print("NOW|", frappe.utils.now())

    print("== A) WORK ORDER'LAR ==")
    rows = frappe.db.sql("""
        SELECT name, docstatus, status, production_item, qty, produced_qty, bom_no, creation, owner
        FROM `tabWork Order`
        WHERE production_item IN ('MMD 0013','MMD 0020','MMD 0027')
           OR bom_no IN ('BOM-MMD 0013-001','BOM-MMD 0020-001','BOM-MMD 0027-001')
        ORDER BY creation DESC LIMIT 40""", as_dict=True)
    print("WO_SAYI|", len(rows))
    for r in rows:
        print("   ", r["creation"], "|", r["name"], "|ds=", r["docstatus"], "|", r["status"], "|",
              r["production_item"], "|qty=", r["qty"], "|prod=", r["produced_qty"], "|bom=", r["bom_no"])

    print()
    print("== B) ITEM DETAYLARI (default_bom vs.) ==")
    for it in ["MMD 0013", "MMD 0020", "MMD 0027", "YRD 0037", "YRD 0026"]:
        d = frappe.db.get_value("Item", it,
            ["item_name", "default_bom", "disabled", "has_batch_no", "allow_zero_valuation_rate",
             "is_stock_item", "stock_uom", "is_purchase_item"], as_dict=True)
        print("ITEM|", it, "|", d)

    print()
    print("== C) BOM DETAYLARI ==")
    for b in ["BOM-MMD 0013-001", "BOM-MMD 0020-001", "BOM-MMD 0027-001"]:
        hdr = frappe.db.get_value("BOM", b,
            ["item", "docstatus", "is_active", "is_default", "creation", "owner", "company"], as_dict=True)
        print("BOM|", b, "|", hdr)
        for r in frappe.db.sql(
                "SELECT idx, item_code, item_name, qty, rate, uom, stock_qty, source_warehouse FROM `tabBOM Item` WHERE parent=%s ORDER BY idx",
                b, as_dict=True):
            print("     ", r)

    print()
    print("== D) STOCK ENTRY TYPE (Repack var mı) ==")
    for r in frappe.db.sql("SELECT name, purpose FROM `tabStock Entry Type` ORDER BY name", as_dict=True):
        print("SET|", r)

    print()
    print("== E) ITEM PRICE / BARCODE ==")
    try:
        for r in frappe.db.sql(
                "SELECT name, item_code, price_list, price_list_rate FROM `tabItem Price` WHERE item_code IN ('YRD 0037','YRD 0026')", as_dict=True):
            print("IP|", r)
    except Exception as e:
        print("IP_HATA|", repr(e)[:90])
    for r in frappe.db.sql("SELECT parent, barcode FROM `tabItem Barcode` WHERE parent IN ('YRD 0037','YRD 0026')", as_dict=True):
        print("BC|", r)

    print()
    print("== F) CANLI REFERANS TARAMASI (taslaklar dahil) ==")
    pairs = [
        ("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
        ("Purchase Invoice", "Purchase Invoice Item"), ("Delivery Note", "Delivery Note Item"),
        ("Sales Invoice", "Sales Invoice Item"), ("Stock Reconciliation", "Stock Reconciliation Item"),
        ("Material Request", "Material Request Item"), ("Purchase Order", "Purchase Order Item"),
        ("Sales Order", "Sales Order Item"), ("Pick List", "Pick List Item"),
    ]
    for dt, child in pairs:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code='YRD 0037' LIMIT 30""", as_dict=True)
        except Exception as e:
            print(f"  {dt}| HATA", repr(e)[:70]); continue
        if rows:
            print(f"  {dt}| {[(r['name'], r['docstatus']) for r in rows]}")
    try:
        rows = frappe.db.sql(
            "SELECT name, docstatus FROM `tabStock Reservation Entry` WHERE item_code='YRD 0037' LIMIT 20", as_dict=True)
        if rows:
            print("  SRE|", [(r["name"], r["docstatus"]) for r in rows])
        else:
            print("  SRE| (yok)")
    except Exception as e:
        print("  SRE| HATA", repr(e)[:80])

    print()
    print("== G) YRD 0037 TÜKETİM FİŞLERİNİN ÜRETİM BAĞLAMI ==")
    for se in ["MAT-STE-2026-00054", "MAT-STE-2026-00126", "MAT-STE-2026-00127", "MAT-STE-2026-00496"]:
        rows = frappe.db.sql(
            "SELECT item_code, qty FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx", se, as_dict=True)
        if rows:
            print("SE|", se, "|", [(r["item_code"], r["qty"]) for r in rows])

    print()
    print("== H) STOK/PARTİ SON DURUM (öncesi) ==")
    print("BIN37|", frappe.db.sql("SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0037'", as_dict=True))
    print("BIN26|", frappe.db.sql("SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))
    print("BATCH|", frappe.db.sql("SELECT name, batch_qty, expiry_date, disabled FROM `tabBatch` WHERE item='YRD 0037'", as_dict=True))
    print("SLE37|", frappe.db.sql("SELECT COUNT(*) c, SUM(actual_qty) t FROM `tabStock Ledger Entry` WHERE item_code='YRD 0037' AND is_cancelled=0", as_dict=True))
    print("SABB37|", frappe.db.sql(
        """SELECT sabb.name, sabb.docstatus, sabb.voucher_no FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name WHERE sbe.item_code='YRD 0037'""", as_dict=True))

    # Öncesi anlık görüntü
    snap = {}
    for it in ["YRD 0037", "YRD 0026"]:
        snap[it] = frappe.get_doc("Item", it).as_dict()
    for b in ["BOM-MMD 0020-001", "BOM-MMD 0027-001", "BOM-MMD 0013-001"]:
        snap[b] = frappe.get_doc("BOM", b).as_dict()
    with open("/home/frappe/yrd37_before.json", "w") as f:
        json.dump(snap, f, indent=1, default=str)
    print("SNAP| /home/frappe/yrd37_before.json yazildi")