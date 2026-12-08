import frappe

BOM = "BOM-MMP 0002-004"
WO = "MFG-WO-2026-00494"
KALEM = "YRD 0013"
QTY = 4.0


def _cols(tab):
    return {c[0] for c in frappe.db.sql("""SELECT column_name FROM information_schema.columns
        WHERE table_name=%s""", tab)}


def _insert(tab, vals):
    cols = _cols(tab)
    v = {k: x for k, x in vals.items() if k in cols}
    keys = ", ".join(f"`{k}`" for k in v)
    ph = ", ".join(f"%({k})s" for k in v)
    frappe.db.sql(f"INSERT INTO `{tab}` ({keys}) VALUES ({ph})", v)


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value("Item", KALEM, ["item_name", "stock_uom", "is_stock_item",
        "last_purchase_rate"], as_dict=True)
    vr = frappe.db.get_value("Bin", {"item_code": KALEM, "warehouse": "Yardımcı Malzeme - FURISAN"},
        "valuation_rate") or 0
    rate = float(vr) or float(it.last_purchase_rate or 0)
    amount = round(QTY * rate, 4)
    print("KALEM|", dict(it), "| rate:", rate, "| amount:", amount)

    # 1) BOM
    b = frappe.db.get_value("BOM", BOM, ["docstatus", "quantity", "is_default"], as_dict=True)
    print("BOM|", dict(b))
    if frappe.db.exists("BOM Item", {"parent": BOM, "item_code": KALEM}):
        print("BOM_SATIR| zaten var, atlandi")
    else:
        idx = frappe.db.sql("SELECT COALESCE(MAX(idx),0)+1 FROM `tabBOM Item` WHERE parent=%s", BOM)[0][0]
        now = frappe.utils.now()
        _insert("tabBOM Item", {
            "name": frappe.generate_hash(length=10), "creation": now, "modified": now,
            "modified_by": "Administrator", "owner": "Administrator", "docstatus": 0, "idx": idx,
            "parent": BOM, "parentfield": "items", "parenttype": "BOM",
            "item_code": KALEM, "item_name": it.item_name, "qty": QTY, "uom": it.stock_uom,
            "stock_qty": QTY, "stock_uom": it.stock_uom, "conversion_factor": 1,
            "rate": rate, "base_rate": rate, "amount": amount, "base_amount": amount,
            "qty_consumed_per_unit": round(QTY / float(b.quantity or 1), 8),
            "include_item_in_manufacturing": 1, "is_stock_item": it.is_stock_item,
            "do_not_explode": 0, "sourced_by_supplier": 0, "is_sub_assembly_item": 0,
            "is_phantom_item": 0, "has_variants": 0, "allow_alternative_item": 0})
        frappe.db.set_value("BOM", BOM, "modified", now, update_modified=False)
        frappe.db.commit()
        print("BOM_EKLENDI| idx:", idx)
    bom = frappe.get_doc("BOM", BOM)
    bom.calculate_cost(save_updates=False)
    frappe.db.set_value("BOM", BOM, {
        "raw_material_cost": bom.raw_material_cost, "base_raw_material_cost": bom.base_raw_material_cost,
        "secondary_items_cost": bom.secondary_items_cost, "base_secondary_items_cost": bom.base_secondary_items_cost,
        "operating_cost": bom.operating_cost, "base_operating_cost": bom.base_operating_cost,
        "total_cost": bom.total_cost, "base_total_cost": bom.base_total_cost}, update_modified=False)
    frappe.db.commit()
    print("BOM_MALIYET|", frappe.db.get_value("BOM", BOM, ["raw_material_cost", "total_cost"], as_dict=True))

    # 2) WO — yalnizca acik (tamamlanmamis) is emrinde satir degisikligi yapilir
    w = frappe.db.get_value("Work Order", WO, ["docstatus", "status", "qty", "bom_no"], as_dict=True)
    print("WO|", dict(w) if w else "YOK")
    if w and w.status in ("Completed", "Closed", "Stopped", "Cancelled"):
        print("WO_ATLANDI| is emri", w.status, "- tamamlanmis WO'ya satir eklenmez; "
              "yeni is emri BOM'dan otomatik alacak")
    elif w and not frappe.db.exists("Work Order Item", {"parent": WO, "item_code": KALEM}):
        req = round(QTY * (float(w.qty) / float(b.quantity or 1)), 4)
        idx = frappe.db.sql("SELECT COALESCE(MAX(idx),0)+1 FROM `tabWork Order Item` WHERE parent=%s", WO)[0][0]
        now = frappe.utils.now()
        _insert("tabWork Order Item", {
            "name": frappe.generate_hash(length=10), "creation": now, "modified": now,
            "modified_by": "Administrator", "owner": "Administrator", "docstatus": 0, "idx": idx,
            "parent": WO, "parentfield": "required_items", "parenttype": "Work Order",
            "item_code": KALEM, "item_name": it.item_name, "required_qty": req,
            "transferred_qty": 0, "consumed_qty": 0, "rate": rate,
            "source_warehouse": "Yardımcı Malzeme - FURISAN"})
        frappe.db.set_value("Work Order", WO, "modified", now, update_modified=False)
        frappe.db.commit()
        print("WO_EKLENDI| idx:", idx, "| required:", req)
    elif w:
        print("WO_SATIR| zaten var, atlandi")

    print("SON_BOM_SATIRLAR|")
    for r in frappe.db.sql("""SELECT idx, item_code, qty, uom, rate, amount FROM `tabBOM Item`
        WHERE parent=%s ORDER BY idx""", BOM, as_dict=True):
        print("   BOMITEM|", dict(r))
    print("SON_WO_SATIRLAR|")
    for r in frappe.db.sql("""SELECT idx, item_code, required_qty, transferred_qty, consumed_qty
        FROM `tabWork Order Item` WHERE parent=%s ORDER BY idx""", WO, as_dict=True):
        print("   WOITEM|", dict(r))
    try:
        frappe.clear_document_cache("BOM", BOM)
        frappe.clear_document_cache("Work Order", WO)
    except Exception:
        pass
    print("BITTI|", frappe.utils.now())