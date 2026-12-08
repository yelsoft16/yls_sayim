import frappe, json


def run():
    out = []
    out.append("NOW|" + str(frappe.utils.now()))
    # bugun olusturulan TUM BOM'lar
    b = frappe.db.sql("""select name, item, item_name, docstatus, is_active, is_default, project,
                                creation, modified, owner
                         from `tabBOM`
                         where creation >= date_sub(now(), interval 2 day)
                         order by creation desc limit 20""", as_dict=True)
    out.append("BOM_RECENT|" + json.dumps(b, default=str, ensure_ascii=False))
    # BOM Creator kayitlari
    bc = frappe.db.sql("""select name, docstatus, creation, owner, modified
                          from `tabBOM Creator` order by creation desc limit 10""", as_dict=True)
    out.append("BOM_CREATOR|" + json.dumps(bc, default=str, ensure_ascii=False))
    # bugunku hata kayitlari - BOM ile ilgili
    el = frappe.db.sql("""select name, method, error, creation
                          from `tabError Log`
                          where creation >= date_sub(now(), interval 3 hour)
                          order by creation desc limit 15""", as_dict=True)
    for r in el:
        r["error"] = (r.get("error") or "")[:300]
    out.append("ERRLOG|" + json.dumps(el, default=str, ensure_ascii=False))
    # bugunku Version kayitlari (BOM/Item)
    v = frappe.db.sql("""select name, docname, ref_doctype, creation, owner
                        from `tabVersion` where ref_doctype in ('BOM','BOM Creator')
                        and creation >= date_sub(now(), interval 3 day)
                        order by creation desc limit 20""", as_dict=True)
    out.append("VERSIONS|" + json.dumps(v, default=str, ensure_ascii=False))
    # bugun olusturulan taslak Item
    it = frappe.db.sql("""select name, item_code, item_name, disabled, item_group, creation, docstatus
                          from `tabItem` where creation >= date_sub(now(), interval 3 day)
                          order by creation desc limit 10""", as_dict=True)
    out.append("ITEM_RECENT|" + json.dumps(it, default=str, ensure_ascii=False))
    open("/tmp/mmd0014e.txt", "w").write("\n".join(out))
    print("\n".join(out)[:6000])


run()
