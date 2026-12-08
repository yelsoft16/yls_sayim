import frappe


def execute():
    items = frappe.db.sql(
        """SELECT name, item_name, item_group, disabled, is_stock_item, has_batch_no,
                  stock_uom, creation, modified_by
           FROM `tabItem`
           WHERE (item_name LIKE '%kapak%' OR item_name LIKE '%KAPAK%')
             AND (item_name LIKE '%teneke%' OR item_name LIKE '%TENEKE%'
                  OR item_name LIKE '%kutu%' OR item_name LIKE '%KUTU%')
           ORDER BY creation""",
        as_dict=True,
    )
    print("BULUNAN|", len(items))
    for r in items:
        print("ITEM|", r.name, "|", r.item_name, "|grup=", r.item_group, "|disabled=", r.disabled,
              "|batch=", r.has_batch_no, "|birim=", r.stock_uom, "|", r.creation, "|", r.modified_by)