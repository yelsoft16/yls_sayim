import frappe, json


def run():
    out = []
    out.append("NOW|" + str(frappe.utils.now()))
    targets = ["MMD 0014", "YABAN MERSİNİ DOLGU % 25", "MMY 0001"]
    for t in targets:
        b = frappe.db.sql("""select name, item, item_name, docstatus, is_active, is_default, project,
                                    quantity, uom, creation, modified, owner, custom_aciklama, total_cost
                             from `tabBOM` where item=%s order by name""", (t,), as_dict=True)
        out.append("BOM|{0}|{1}".format(t, json.dumps(b, default=str, ensure_ascii=False)))
        out.append("ITEM_DEFAULT_BOM|{0}|{1}".format(
            t, frappe.db.get_value("Item", t, "default_bom")))
    # son 24 saatte olusturulan BOM'lar
    recent = frappe.db.sql("""select name, item, item_name, docstatus, is_active, project, creation, owner
                              from `tabBOM` where creation >= now() - interval 2 day
                              order by creation desc limit 20""", as_dict=True)
    out.append("RECENT_BOM|" + json.dumps(recent, default=str, ensure_ascii=False))
    open("/tmp/mmd0014c.txt", "w").write("\n".join(out))
    print("\n".join(out)[:4000])


run()
