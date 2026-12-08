import frappe

BOM = "BOM-MMT 0001-003"


def execute():
    print("NOW|", frappe.utils.now())
    toplam = frappe.db.sql("SELECT SUM(amount) FROM `tabBOM Item` WHERE parent=%s", BOM)[0][0]
    print("SATIR_TOPLAM_AMOUNT|", toplam)
    print("ONCE|", frappe.db.get_value("BOM", BOM, ["raw_material_cost", "secondary_items_cost",
        "operating_cost", "total_cost", "base_raw_material_cost", "base_total_cost"], as_dict=True))
    bom = frappe.get_doc("BOM", BOM)
    bom.calculate_cost(save_updates=False)
    vals = {
        "raw_material_cost": bom.raw_material_cost,
        "base_raw_material_cost": bom.base_raw_material_cost,
        "secondary_items_cost": bom.secondary_items_cost,
        "base_secondary_items_cost": bom.base_secondary_items_cost,
        "operating_cost": bom.operating_cost,
        "base_operating_cost": bom.base_operating_cost,
        "total_cost": bom.total_cost,
        "base_total_cost": bom.base_total_cost,
    }
    frappe.db.set_value("BOM", BOM, vals, update_modified=False)
    frappe.db.commit()
    print("SONRA|", frappe.db.get_value("BOM", BOM, list(vals.keys()), as_dict=True))
    print("CHECK| raw = satir toplam:", abs(float(bom.raw_material_cost) - float(toplam)) < 0.01)
    try:
        frappe.clear_document_cache("BOM", BOM)
    except Exception:
        pass
    print("BITTI|", frappe.utils.now())