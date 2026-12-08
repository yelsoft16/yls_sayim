import frappe


def execute():
    # Biber geçen ürünler
    items = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, disabled
           FROM `tabItem`
           WHERE (item_name LIKE '%%BİBER%%' OR item_name LIKE '%%BIBER%%' OR item_name LIKE '%%biber%%')
           ORDER BY item_group, name""",
        as_dict=True,
    )
    print("BIBER_URUN|", len(items))
    for i in items:
        print("  |", i.name, "|", i.item_name, "|", i.item_group, "|", i.stock_uom, "|batch=", i.has_batch_no, "|dis=", i.disabled)