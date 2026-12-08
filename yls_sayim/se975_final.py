import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("ESKI|", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00975",
        ["docstatus", "posting_date"], as_dict=True))
    print("YENI|", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00977",
        ["docstatus", "posting_date", "posting_time", "work_order", "fg_completed_qty"], as_dict=True))
    print("YENI_KALEMLER|", frappe.db.sql("""SELECT item_code, qty, basic_rate, stock_uom
        FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00977'
        AND item_code IN ('YRD 0013','MMP 0002')""", as_dict=True))
    print("FG_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code='MMP 0002' AND actual_qty != 0""", as_dict=True))
    print("YRD_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code='YRD 0013' AND actual_qty != 0""", as_dict=True))
    print("WO|", frappe.db.get_value("Work Order", "MFG-WO-2026-00494",
        ["status", "produced_qty", "qty"], as_dict=True))
    print("WO_YRD|", frappe.db.sql("""SELECT required_qty, consumed_qty FROM `tabWork Order Item`
        WHERE parent='MFG-WO-2026-00494' AND item_code='YRD 0013'""", as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("NEGATIF_BIN|", frappe.db.sql("""SELECT item_code, warehouse, actual_qty FROM tabBin
        WHERE actual_qty < 0 AND item_code IN ('HMP 0004','YMŞ P1','YMŞ P2','YRD 0006','YRD 0004',
        'AMB 00077','AMB 00075','AMB 00017','AMB 0001','YRD 0013','MMP 0002','YMŞ P','YMM 0022')""", as_dict=True))