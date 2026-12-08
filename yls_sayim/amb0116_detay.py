import frappe

KOD = "AMB 0116"


def execute():
    print("NOW|", frappe.utils.now())
    print("== SLE TUMU (kronolojik) ==")
    for r in frappe.db.sql("""SELECT posting_date, posting_time, voucher_type vt, voucher_no vn,
            actual_qty q, qty_after_transaction qat, valuation_rate vr, stock_value_difference svd,
            creation, owner FROM `tabStock Ledger Entry` WHERE item_code=%s
            ORDER BY posting_date, posting_time, creation""", KOD, as_dict=True):
        print("SLE|", dict(r))

    print("== MAT-RECO-2026-00142 DETAY ==")
    se = frappe.db.get_value("Stock Reconciliation", "MAT-RECO-2026-00142",
        ["docstatus", "purpose", "posting_date", "posting_time", "owner", "creation", "company", "cost_center"], as_dict=True)
    print("RECO|", se)
    for r in frappe.db.sql("""SELECT idx, item_code, warehouse, batch_no, qty, valuation_rate
            FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00142' AND item_code=%s""", KOD, as_dict=True):
        print("RECO_ROW|", dict(r))
    # toplam satir sayisi
    n = frappe.db.sql("SELECT COUNT(*) FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00142'")[0][0]
    print("RECO_SATIR_TOPLAM|", n)
    if n > 50:
        for r in frappe.db.sql("""SELECT COUNT(*) n, SUM(IFNULL(qty,0)) q, SUM(IFNULL(valuation_rate,0)) vr
                FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00142'""", as_dict=True):
            print("RECO_OZET|", dict(r))

    print("== MAT-STE-2026-00791 DETAY ==")
    ste = frappe.db.get_value("Stock Entry", "MAT-STE-2026-00791",
        ["docstatus", "stock_entry_type", "purpose", "posting_date", "owner", "creation", "work_order", "from_warehouse", "to_warehouse"], as_dict=True)
    print("STE|", ste)
    for r in frappe.db.sql("""SELECT idx, item_code, qty, s_warehouse, t_warehouse, batch_no, use_serial_batch_fields
            FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00791' ORDER BY idx""", as_dict=True):
        print("STE_ROW|", dict(r))

    print("== 00007 DETAYI (acilis) ==")
    for r in frappe.db.sql("""SELECT idx, item_code, warehouse, batch_no, qty, valuation_rate
            FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00007' AND item_code=%s""", KOD, as_dict=True):
        print("R7_ROW|", dict(r))

    print("== BIN TEKRAR ==")
    for r in frappe.db.sql("SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s", KOD, as_dict=True):
        print("BIN|", dict(r))

    print("== BU URUNU TUKETEN URETIMLER (son 5) ==")
    for r in frappe.db.sql("""SELECT sed.parent, se.posting_date, se.stock_entry_type, se.work_order, sed.qty
            FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
            WHERE sed.item_code=%s AND se.docstatus=1 ORDER BY se.posting_date DESC LIMIT 6""", KOD, as_dict=True):
        print("USE|", dict(r))

    print("DONE|", frappe.utils.now())