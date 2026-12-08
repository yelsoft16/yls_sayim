import frappe


def execute():
    print("NOW|", frappe.utils.now())
    cols = [c[0] for c in frappe.db.sql("""SELECT column_name FROM information_schema.columns
        WHERE table_name='tabStock Entry Detail'""")]
    print("KOLONLAR|", cols)
    for d in frappe.db.sql("""SELECT * FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00975'
        ORDER BY idx""", as_dict=True):
        print("SATIR|", {k: d.get(k) for k in ("idx", "item_code", "qty", "uom", "s_warehouse",
            "t_warehouse", "basic_rate", "valuation_rate", "is_finished_item", "secondary_item_type",
            "cost_allocation_per", "conversion_factor", "allow_zero_valuation_rate", "batch_no",
            "use_serial_batch_fields", "expense_account", "cost_center", "project", "material_request",
            "against_stock_entry", "description")})