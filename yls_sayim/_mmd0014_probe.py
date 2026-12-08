import frappe, json


def run():
    out = []
    out.append("NOW|" + str(frappe.utils.now()))

    # 1) Item MMD 0014
    it = frappe.db.sql("""select name, item_code, item_name, item_group, disabled, default_bom, stock_uom
                          from `tabItem` where item_code like '%%MMD 0014%%' or item_code like '%%MMD0014%%'
                          order by item_code""", as_dict=True)
    out.append("ITEM|" + json.dumps(it, default=str, ensure_ascii=False))
    if it:
        code = it[0]["item_code"]
        boms = frappe.db.sql("""select name, item, item_name, docstatus, is_active, is_default, project,
                                       quantity, uom, creation, modified, custom_aciklama, amended_from, total_cost
                                from `tabBOM` where item=%s order by name""", (code,), as_dict=True)
        out.append("BOMS|" + json.dumps(boms, default=str, ensure_ascii=False))

    # 2) PROJ-0011
    pr = frappe.db.sql("""select name, project_name, status, source_arge_talebi, arge_request_type,
                                 customer, company, creation, docstatus
                          from `tabProject` where name in ('PROJ-0011','PROJ-0014') or name like '%%PROJ-001%%'
                          order by name""", as_dict=True)
    out.append("PROJECTS|" + json.dumps(pr, default=str, ensure_ascii=False))

    # tum projeler (kisa liste)
    allpr = frappe.db.sql("""select name, project_name, status, source_arge_talebi
                             from `tabProject` order by name""", as_dict=True)
    out.append("ALL_PROJ|" + json.dumps(allpr, default=str, ensure_ascii=False))

    # 3) ilgili Ar-Ge Talebi
    try:
        req = frappe.db.sql("""select name, workflow_state, `product`, `project`, request_type, customer
                               from `tabAr-Ge Talebi` where `product` in ('MMD 0014') order by name""",
                            as_dict=True)
        out.append("REQ|" + json.dumps(req, default=str, ensure_ascii=False))
    except Exception as e:
        out.append("REQ_ERR|" + str(e)[:120])

    # 4) BOM uzerindeki proje kullanimi
    out.append("BOM_PRJ|" + json.dumps(frappe.db.sql(
        "select name, item, project from `tabBOM` where ifnull(project,'')!='' order by name",
        as_dict=True), default=str, ensure_ascii=False))

    open("/tmp/mmd0014.txt", "w").write("\n".join(out))
    print("\n".join(out))


run()
