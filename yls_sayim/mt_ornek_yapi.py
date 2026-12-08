import frappe


def execute():
    # Çok satırlı Material Transfer'lerde satır yapısı: item değişimi var mı?
    ornekler = frappe.db.sql(
        """
        SELECT parent, COUNT(*) cnt, SUM(item_code <> FIRST_VALUE(item_code) OVER (PARTITION BY parent)) fark
        FROM `tabStock Entry Detail`
        WHERE parent IN (SELECT name FROM `tabStock Entry` WHERE purpose='Material Transfer' AND docstatus=1)
        GROUP BY parent HAVING cnt>=2
        ORDER BY parent DESC LIMIT 15
        """,
        as_dict=True,
    )
    print("COKLU_MT|", ornekler)
    for o in ornekler[:8]:
        det = frappe.db.sql(
            """SELECT item_code, s_warehouse, t_warehouse, qty, batch_no
               FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""",
            o.parent,
            as_dict=True,
        )
        print("ORN|", o.parent)
        for d in det:
            print("   |", d.item_code, "|s=", d.s_warehouse, "|t=", d.t_warehouse, "|q=", d.qty, "|batch=", d.batch_no)