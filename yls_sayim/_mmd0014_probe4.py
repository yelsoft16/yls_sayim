import frappe, json


def run():
    out = []
    out.append("NOW|" + str(frappe.utils.now()))
    for t in ["MMD 0014", "YABAN MERSİNİ DOLGU % 25", "MMY 0001"]:
        b = frappe.db.sql("""select name, item, item_name, docstatus, is_active, is_default, project,
                                    quantity, uom, creation, modified, owner, modified_by, custom_aciklama,
                                    total_cost, allow_alternative_item
                             from `tabBOM` where item=%s order by creation desc""", (t,), as_dict=True)
        out.append("BOM|{0}|{1}".format(t, json.dumps(b, default=str, ensure_ascii=False)))
    open("/tmp/mmd0014d.txt", "w").write("\n".join(out))
    print("\n".join(out)[:5000])


run()
