import frappe, json


def run():
    out = []
    out.append("NOW|" + str(frappe.utils.now()))

    # 1) YABAN gecen item kodlari
    it = frappe.db.sql("""select name, item_code, item_name, item_group, disabled, default_bom, stock_uom
                          from `tabItem` where item_name like '%%YABAN%%' order by item_code""", as_dict=True)
    out.append("ITEMS_YABAN|" + json.dumps(it, default=str, ensure_ascii=False))

    # 2) YABAN gecen BOM'lar (item_name ve bom name)
    b1 = frappe.db.sql("""select name, item, item_name, docstatus, is_active, is_default, project,
                                 quantity, uom, creation, custom_aciklama
                          from `tabBOM` where item_name like '%%YABAN%%' order by name""", as_dict=True)
    out.append("BOM_YABAN|" + json.dumps(b1, default=str, ensure_ascii=False))

    b2 = frappe.db.sql("""select name, item, item_name, docstatus, is_active, project
                          from `tabBOM` where item like '%%0014%%' or name like '%%0014%%' order by name""", as_dict=True)
    out.append("BOM_0014LIKE|" + json.dumps(b2, default=str, ensure_ascii=False))

    # 3) REQ-2026-0019 dokumani
    try:
        req = frappe.get_doc("Ar-Ge Talebi", "REQ-2026-0019")
        d = req.as_dict()
        for k in list(d.keys()):
            if d[k] in (None, "", [], 0):
                d.pop(k)
        out.append("REQ0019|" + json.dumps(d, default=str, ensure_ascii=False)[:4000])
    except Exception as e:
        out.append("REQ0019_ERR|" + str(e)[:150])

    # 4) BOM Item'da MMD 0014 ham madde olarak kullaniliyor mu
    row = frappe.db.sql("""select distinct parent from `tabBOM Item` where item_code='MMD 0014'
                           and parenttype='BOM' limit 10""", as_dict=True)
    out.append("USED_AS_RM|" + json.dumps(row, default=str, ensure_ascii=False))

    # 5) MMD 0014 stok hareketi / is emri var mi
    se = frappe.db.sql("""select distinct se.name, se.stock_entry_type, se.posting_date, se.docstatus, se.bom_no
                          from `tabStock Entry Detail` sed join `tabStock Entry` se on se.name=sed.parent
                          where sed.item_code='MMD 0014' order by se.posting_date desc limit 10""", as_dict=True)
    out.append("SE|" + json.dumps(se, default=str, ensure_ascii=False))
    wo = frappe.db.sql("""select name, production_item, bom_no, status, docstatus, creation
                          from `tabWork Order` where production_item='MMD 0014' order by creation desc limit 10""", as_dict=True)
    out.append("WO|" + json.dumps(wo, default=str, ensure_ascii=False))

    # 6) silinmis BOM?
    dd = frappe.db.sql("""select deleted_name, deleted_doctype, new_name, restored, creation
                          from `tabDeleted Document` where deleted_doctype='BOM'
                             and (deleted_name like '%%0014%%' or deleted_name like '%%YABAN%%')
                          order by creation desc limit 10""", as_dict=True)
    out.append("DELETED|" + json.dumps(dd, default=str, ensure_ascii=False))

    open("/tmp/mmd0014b.txt", "w").write("\n".join(out))
    print("\n".join(out)[:5000])


run()
