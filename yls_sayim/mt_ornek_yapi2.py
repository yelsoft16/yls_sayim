import frappe


def execute():
    # Çok satırlı, item değişen Material Transfer'ler (basit SQL)
    coklu = frappe.db.sql(
        """SELECT parent FROM `tabStock Entry Detail`
           WHERE parent IN (SELECT name FROM `tabStock Entry`
                            WHERE purpose='Material Transfer' AND docstatus=1)
           GROUP BY parent HAVING COUNT(*)>=2
           ORDER BY MAX(creation) DESC LIMIT 12""",
        as_dict=True,
    )
    for o in coklu:
        det = frappe.db.sql(
            """SELECT item_code, s_warehouse, t_warehouse, qty, batch_no, uom
               FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""",
            o.parent,
            as_dict=True,
        )
        kodlar = set(d["item_code"] for d in det)
        if len(kodlar) < 2:
            continue
        print("ORN_MT|", o.parent)
        for d in det:
            print("   |", d.item_code, "|s=", d.s_warehouse, "|t=", d.t_warehouse, "|q=", d.qty, "|batch=", d.batch_no)
    print("TARAMA_BITTI")