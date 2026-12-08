import frappe

BOM = "BOM-MMT 0001-003"
KALEM = "YRD 0004"
ADET = 0.0063


def execute():
    print("NOW|", frappe.utils.now())
    b = frappe.db.get_value("BOM", BOM, ["docstatus", "is_active", "is_default", "quantity",
        "rm_cost_as_per", "raw_material_cost", "total_cost", "base_raw_material_cost",
        "base_total_cost", "currency"], as_dict=True)
    print("BOM|", dict(b))
    if not b or b.docstatus != 1:
        print("DURDU| BOM onayli degil")
        return
    var = frappe.db.sql("SELECT name FROM `tabBOM Item` WHERE parent=%s AND item_code=%s", (BOM, KALEM))
    if var:
        print("DURDU| kalem zaten BOM'da:", var)
        return

    it = frappe.db.get_value("Item", KALEM, ["item_name", "stock_uom", "is_stock_item",
        "last_purchase_rate"], as_dict=True)
    vr = frappe.db.get_value("Bin", {"item_code": KALEM, "warehouse": "Yardımcı Malzeme - FURISAN"},
        "valuation_rate") or 0
    if (b.rm_cost_as_per or "") == "Last Purchase Rate":
        rate = float(it.last_purchase_rate or 0)
    else:
        rate = float(vr or 0) or float(it.last_purchase_rate or 0)
    amount = round(ADET * rate, 4)
    print("KALEM|", dict(it), "| rate:", rate, "| amount:", amount)

    idx = frappe.db.sql("SELECT COALESCE(MAX(idx),0)+1 FROM `tabBOM Item` WHERE parent=%s", BOM)[0][0]
    name = frappe.generate_hash(length=10)
    now = frappe.utils.now()
    frappe.db.sql("""INSERT INTO `tabBOM Item`
        (name, creation, modified, modified_by, owner, docstatus, idx, parent, parentfield, parenttype,
         item_code, item_name, qty, uom, stock_qty, stock_uom, conversion_factor, rate, base_rate,
         amount, base_amount, qty_consumed_per_unit, include_item_in_manufacturing, is_stock_item,
         do_not_explode, sourced_by_supplier, is_sub_assembly_item, is_phantom_item, has_variants,
         allow_alternative_item)
        VALUES (%(name)s, %(now)s, %(now)s, 'Administrator', 'Administrator', 0, %(idx)s, %(bom)s,
         'items', 'BOM', %(kalem)s, %(kname)s, %(qty)s, %(uom)s, %(qty)s, %(uom)s, 1, %(rate)s,
         %(rate)s, %(amount)s, %(amount)s, %(qty)s, 1, %(stok)s, 0, 0, 0, 0, 0, 0)""",
        {"name": name, "now": now, "idx": idx, "bom": BOM, "kalem": KALEM, "kname": it.item_name,
         "qty": ADET, "uom": it.stock_uom, "rate": rate, "amount": amount,
         "stok": it.is_stock_item})
    frappe.db.set_value("BOM", BOM, "modified", now)
    frappe.db.commit()
    print("EKLEDI|", KALEM, "| idx:", idx, "| satir:", name)

    bom = frappe.get_doc("BOM", BOM)
    try:
        bom.calculate_cost(save_updates=True)
        frappe.db.commit()
        print("MALIYET_GUNCELLENDI|")
    except Exception as e:
        print("MALIYET_UYARI|", repr(e)[:300])

    print("SON_BOM|", frappe.db.get_value("BOM", BOM, ["raw_material_cost", "total_cost",
        "base_raw_material_cost", "base_total_cost", "modified"], as_dict=True))
    print("SON_SATIRLAR|")
    for r in frappe.db.sql("""SELECT idx, item_code, item_name, qty, uom, rate, amount
        FROM `tabBOM Item` WHERE parent=%s ORDER BY idx""", BOM, as_dict=True):
        print("   SATIR|", dict(r))
    try:
        frappe.clear_cache(doctype="BOM")
        frappe.clear_document_cache("BOM", BOM)
    except Exception:
        pass
    print("DURUM| docstatus:", frappe.db.get_value("BOM", BOM, "docstatus"),
          "| default:", frappe.db.get_value("BOM", BOM, "is_default"))
    print("BITTI|", frappe.utils.now())