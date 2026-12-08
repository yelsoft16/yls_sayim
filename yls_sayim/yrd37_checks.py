import frappe

ITEMLER = ("YRD 0037", "YRD 0026")


def execute():
    print("NOW|", frappe.utils.now())

    print("== 0) ALLURA / E-129 / GIDA BOYASI TÜM KARTLAR ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, item_group, disabled, has_batch_no FROM `tabItem`
               WHERE item_name LIKE %s OR item_name LIKE %s OR item_name LIKE %s OR item_name LIKE %s
               ORDER BY name""",
            ("%ALLURA%", "%E 129%", "%E-129%", "%GIDA BOYASI%"), as_dict=True):
        print("  ", r["name"], "|", r["item_name"], "|", r["item_group"], "|ds=", r["disabled"],
              "|hb=", r["has_batch_no"])

    print()
    print("== 1) BELGE KULLANIMLARI (tüm statüler) ==")
    pairs = [
        ("Stock Entry", "Stock Entry Detail"),
        ("Purchase Receipt", "Purchase Receipt Item"),
        ("Purchase Invoice", "Purchase Invoice Item"),
        ("Delivery Note", "Delivery Note Item"),
        ("Sales Invoice", "Sales Invoice Item"),
        ("Stock Reconciliation", "Stock Reconciliation Item"),
        ("Material Request", "Material Request Item"),
        ("Purchase Order", "Purchase Order Item"),
        ("Pick List", "Pick List Item"),
        ("Quality Inspection", "Quality Inspection Reading"),
        ("BOM", "BOM Item"),
    ]
    for dt, child in pairs:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus, p.creation, p.owner FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code IN ('YRD 0037','YRD 0026')
                    ORDER BY p.creation DESC LIMIT 20""", as_dict=True)
        except Exception as e:
            print(f"  {dt}| HATA", repr(e)[:80])
            continue
        if rows:
            print(f"-- {dt} ({len(rows)})")
            for r in rows:
                print("   ", r["creation"], "|", r["name"], "|ds=", r["docstatus"], "|", r["owner"])

    print()
    print("== 2) SADECE TASLAKLAR ==")
    any_draft = False
    for dt, child in pairs:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, c.item_code, p.creation, p.owner FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code IN ('YRD 0037','YRD 0026') AND p.docstatus=0
                    ORDER BY p.creation DESC LIMIT 10""", as_dict=True)
        except Exception:
            continue
        for r in rows:
            any_draft = True
            print("  DRAFT|", dt, "|", r["creation"], "|", r["name"], "|", r["item_code"], "|", r["owner"])
    if not any_draft:
        print("   (taslak yok)")

    print()
    print("== 3) SON 5 GÜNDE GÜNCELLENEN İLGİLİ BELGELER ==")
    hit = False
    for dt, child in pairs:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus, p.modified, p.modified_by FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code IN ('YRD 0037','YRD 0026') AND p.modified >= DATE_SUB(NOW(), INTERVAL 5 DAY)
                    ORDER BY p.modified DESC LIMIT 10""", as_dict=True)
        except Exception:
            continue
        for r in rows:
            hit = True
            print("  MOD|", dt, "|", r["modified"], "|", r["name"], "|ds=", r["docstatus"], "|", r["modified_by"])
    if not hit:
        print("   (yok)")

    print()
    print("== 4) KART KARŞILAŞTIRMASI ==")
    for k in ITEMLER:
        d = frappe.get_doc("Item", k)
        alanlar = ["item_name", "item_group", "stock_uom", "has_batch_no", "create_new_batch",
                   "batch_number_series", "has_serial_no", "is_stock_item", "is_purchase_item",
                   "is_sales_item", "disabled", "is_fixed_asset", "default_material_request_type",
                   "safety_stock", "lead_time_days", "valuation_method", "allow_alternative_item",
                   "include_item_in_manufacturing"]
        vals = {}
        for f in alanlar:
            if d.meta.has_field(f):
                vals[f] = d.get(f)
        print("  I|", k, vals)
        for child in ["uoms", "item_defaults", "reorder_levels", "supplier_items", "barcodes", "taxes"]:
            rs = d.get(child) or []
            if rs:
                out = []
                for r in rs[:6]:
                    rd = r.as_dict()
                    out.append({kk: vv for kk, vv in rd.items()
                                if kk in ("uom", "conversion_factor", "company", "warehouse", "supplier",
                                          "barcode", "item_tax_template", "default_warehouse")})
                print("  CH|", k, child, out)
    for t, col in [("Item Price", "item_code"), ("Item Barcode", "parent"),
                   ("Item Alternative", "item_code"), ("Item Manufacturer", "parent")]:
        try:
            rows = frappe.db.sql(
                f"SELECT * FROM `tab{t}` WHERE {col} IN ('YRD 0037','YRD 0026') LIMIT 10", as_dict=True)
        except Exception as e:
            print("  PRC_HATA|", t, repr(e)[:60])
            continue
        if rows:
            print(f"-- {t}")
            for r in rows:
                print("   ", r)

    print()
    print("== 5) PARTİLER ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, disabled, manufacturing_date, expiry_date, supplier, creation, owner
               FROM `tabBatch` WHERE item IN ('YRD 0037','YRD 0026') ORDER BY creation""", as_dict=True):
        print("  B|", r)

    print()
    print("== 6) BOM'LAR ==")
    for b in ["BOM-MMD 0013-001", "BOM-MMD 0020-001", "BOM-MMD 0027-001"]:
        h = frappe.db.sql(
            """SELECT name, item, docstatus, is_active, is_default, version, creation, owner, quantity, uom
               FROM `tabBOM` WHERE name=%s""", b, as_dict=True)
        print("  BOM|", h)
        for l in frappe.db.sql(
                """SELECT idx, item_code, item_name, qty, rate, uom, stock_uom, stock_qty, source_warehouse
                   FROM `tabBOM Item` WHERE parent=%s ORDER BY idx""", b, as_dict=True):
            print("     ", l["idx"], "|", l["item_code"], "|", l["item_name"], "|", l["qty"], l["uom"],
                  "|rate=", l["rate"], "|sw=", l["source_warehouse"])

    print()
    print("== 7) ÜRÜNLER (MMD 0013/0020/0027) ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, item_group, disabled FROM `tabItem`
               WHERE name IN ('MMD 0013','MMD 0020','MMD 0027')""", as_dict=True):
        print("  P|", r)

    print()
    print("== 8) WORK ORDER'LAR ==")
    rows = frappe.db.sql(
        """SELECT name, docstatus, status, production_item, qty, produced_qty, bom_no, creation
           FROM `tabWork Order` WHERE production_item IN ('MMD 0013','MMD 0020','MMD 0027')
           ORDER BY creation DESC LIMIT 30""", as_dict=True)
    if not rows:
        print("   (yok)")
    for r in rows:
        print("  WO|", r["creation"], "|", r["name"], "|ds=", r["docstatus"], "|", r["status"],
              "|", r["production_item"], "|qty=", r["qty"], "|prod=", r["produced_qty"], "|bom=", r["bom_no"])

    print()
    print("== 9) ÜRETİM GEÇMİŞİ (MMD 0013/0020/0027) ==")
    for it in ["MMD 0013", "MMD 0020", "MMD 0027"]:
        rows = frappe.db.sql(
            """SELECT DISTINCT p.name, p.creation, p.docstatus FROM `tabStock Entry Detail` c
               JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.creation DESC LIMIT 6""", it, as_dict=True)
        print("  IT|", it, [(r["name"], str(r["creation"])[:16], r["docstatus"]) for r in rows])

    print()
    print("== 10) YARDIMCI MALZEME PARTİ İSTATİSTİĞİ ==")
    for r in frappe.db.sql(
            """SELECT has_batch_no, COUNT(*) c FROM `tabItem`
               WHERE item_group='YARDIMCI MALZEME' AND is_stock_item=1 AND disabled=0
               GROUP BY has_batch_no""", as_dict=True):
        print("  ", r)
    for r in frappe.db.sql(
            """SELECT has_batch_no, COUNT(*) c FROM `tabItem`
               WHERE name LIKE 'YRD %%' AND is_stock_item=1 AND disabled=0 GROUP BY has_batch_no""", as_dict=True):
        print("  YRD|", r)

    print()
    print("== 11) ÖNCEKİ ITEM SİLME/BİRLEŞTİRME İZLERİ ==")
    rows = frappe.db.sql(
        """SELECT deleted_name, creation, owner FROM `tabDeleted Document`
           WHERE deleted_doctype='Item' ORDER BY creation DESC LIMIT 15""", as_dict=True)
    if not rows:
        print("   (Item silme izi yok)")
    for r in rows:
        print("  DEL|", r["creation"], "|", r["deleted_name"], "|", r["owner"])
    rows = frappe.db.sql(
        """SELECT creation, owner, reference_name, LEFT(content,180) c FROM `tabComment`
           WHERE reference_doctype='Item' AND (content LIKE '%%birleş%%' OR content LIKE '%%merge%%'
             OR content LIKE '%%renamed%%' OR content LIKE '%%yeniden ad%%')
           ORDER BY creation DESC LIMIT 15""", as_dict=True)
    for r in rows:
        print("  CM|", r["creation"], "|", r["reference_name"], "|", (r["c"] or "")[:140])

    print()
    print("== 12) YRD 0037 SON DURUM ==")
    print("  SLE|", frappe.db.sql(
        """SELECT COUNT(*) c, SUM(actual_qty) t FROM `tabStock Ledger Entry`
           WHERE item_code='YRD 0037' AND is_cancelled=0""", as_dict=True))
    print("  BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='YRD 0037'", as_dict=True))
    print("  SBE|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE item_code='YRD 0037'", as_dict=True))