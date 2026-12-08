import frappe

KOD = "MME 0013"


def execute():
    print("NOW|", frappe.utils.now())
    print("ITEM|", frappe.db.get_value("Item", KOD, ["item_name", "stock_uom", "default_bom", "has_batch_no", "is_stock_item", "disabled"], as_dict=True))
    boms = frappe.db.sql("""SELECT name, item, quantity, docstatus, is_active, is_default, with_operations,
        process_loss_percentage, creation FROM `tabBOM` WHERE item=%s ORDER BY creation DESC""", KOD, as_dict=True)
    print("BOM_N|", len(boms))
    for b in boms:
        print("BOM|", dict(b))
    best = None
    if boms:
        act = [b for b in boms if b["docstatus"] == 1 and b["is_active"] == 1]
        best = (act[0] if act else boms[0])["name"]
        print("SECILEN_BOM|", best)
        try:
            cols = [r[0] for r in frappe.db.sql("SELECT column_name FROM information_schema.columns WHERE table_name='tabBOM Item'")]
            print("BOMITEM_COLS|", cols)
            for r in frappe.db.sql("SELECT * FROM `tabBOM Item` WHERE parent=%s ORDER BY idx", best, as_dict=True):
                print("BOMITEM|", dict(r))
        except Exception as e:
            print("BOMITEM_ERR|", repr(e)[:300])
        print("SCRAP_TABLES|", frappe.db.sql("SHOW TABLES LIKE '%BOM%Scrap%'"))
        try:
            for r in frappe.db.sql("SELECT * FROM `tabBOM Scrap Item` WHERE parent=%s ORDER BY idx", best, as_dict=True):
                print("SCRAP|", dict(r))
        except Exception as e:
            print("SCRAP_ERR|", repr(e)[:300])
    print("== WORK ORDER OZELLESTIRMELERI ==")
    for r in frappe.db.sql("""SELECT name, field_name, property, value FROM `tabProperty Setter`
        WHERE doc_type='Work Order' ORDER BY field_name""", as_dict=True):
        print("PS|", dict(r))
    for r in frappe.db.sql("""SELECT name, fieldname, fieldtype, reqd, options FROM `tabCustom Field`
        WHERE dt='Work Order' ORDER BY fieldname""", as_dict=True):
        print("CF|", dict(r))
    for r in frappe.db.sql("SELECT name FROM `tabClient Script` WHERE dt='Work Order' AND enabled=1", as_dict=True):
        print("CS|", dict(r))
    for r in frappe.db.sql("SELECT name, script_type FROM `tabServer Script` WHERE reference_doctype='Work Order' AND disabled=0", as_dict=True):
        print("SS|", dict(r))
    for r in frappe.db.sql("SELECT field, value FROM tabSingles WHERE doctype='Manufacturing Settings' ORDER BY field", as_dict=True):
        print("MS|", r["field"], "=", r["value"])
    for r in frappe.db.sql("SELECT name, disabled FROM tabWarehouse WHERE name LIKE '%Hurda%' OR name LIKE '%Scrap%'", as_dict=True):
        print("WH|", dict(r))
    if best:
        wo = frappe.new_doc("Work Order")
        wo.production_item = KOD
        wo.bom_no = best
        wo.qty = 1
        wo.company = "Furisan Gıda Sanayi"
        try:
            wo.insert()
            print("WO_OK|", wo.name, "| scrap=", repr(wo.scrap_warehouse), "| wip=", repr(wo.wip_warehouse),
                  "| fg=", repr(wo.fg_warehouse), "| src=", repr(wo.source_warehouse))
            frappe.db.rollback()
            print("WO_ROLLBACK| temizlendi")
        except Exception as e:
            frappe.db.rollback()
            print("WO_HATA|", repr(e)[:800])
    print("DONE|", frappe.utils.now())