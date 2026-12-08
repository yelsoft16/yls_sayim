import frappe

def execute():
    for r in frappe.db.sql("""SELECT po.name, po.supplier, po.transaction_date, po.status,
        poi.qty, poi.received_qty, (poi.qty - poi.received_qty) AS kalan
        FROM `tabPurchase Order Item` poi JOIN `tabPurchase Order` po ON po.name=poi.parent
        WHERE poi.item_code='HME 0003' AND po.docstatus=1
          AND po.status NOT IN ('Closed','Completed','Cancelled')
        ORDER BY po.transaction_date DESC""", as_dict=True):
        print("PO|", dict(r))
