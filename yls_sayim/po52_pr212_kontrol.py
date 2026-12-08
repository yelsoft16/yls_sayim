import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== PO 52 ==")
    for r in frappe.db.sql("""SELECT name, status, transaction_date
        FROM `tabPurchase Order` WHERE name='PUR-ORD-2026-00052'""", as_dict=True):
        print("PO|", dict(r))
    for r in frappe.db.sql("""SELECT item_code, qty, rate, amount, received_qty, warehouse
        FROM `tabPurchase Order Item` WHERE parent='PUR-ORD-2026-00052'""", as_dict=True):
        print("POI|", dict(r))

    print("== PR 212 ==")
    for r in frappe.db.sql("""SELECT name, supplier, owner, docstatus, status, posting_date, creation
        FROM `tabPurchase Receipt` WHERE name='MAT-PRE-2026-00212'""", as_dict=True):
        print("PR|", dict(r))
    for r in frappe.db.sql("""SELECT item_code, qty, rate, amount, purchase_order
        FROM `tabPurchase Receipt Item` WHERE parent='MAT-PRE-2026-00212'""", as_dict=True):
        print("PRI|", dict(r))

    print("== YRD varyant taramasi (genis) ==")
    for r in frappe.db.sql("""SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
        WHERE name LIKE 'YRD 00%'
        AND (name LIKE '%0055%' OR name LIKE '%0032%' OR name LIKE '%0056%')
        ORDER BY name""", as_dict=True):
        print("V|", dict(r))
    print("(bitti)")

    print("== Uc kalem son durum ==")
    for r in frappe.db.sql("""SELECT name, has_batch_no, disabled FROM `tabItem`
        WHERE name IN ('YRD 0055','YRD 0032','YRD 0056') ORDER BY name""", as_dict=True):
        print("HB|", dict(r))

    print("== XLSX icerik dogrulama ==")
    try:
        from openpyxl import load_workbook
        wb = load_workbook("/home/frappe/YRD0048_Avicel_Dogrulama_25-09-2026.xlsx")
        print("SHEETS|", wb.sheetnames)
        ws = wb["Özet"]
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i > 8:
                break
            print("R|", row)
        ws2 = wb["MML0006 Fiş Dökümü"]
        rows2 = list(ws2.iter_rows(values_only=True))
        print("FICHE_N|", len(rows2) - 2)
        print("FICHE_ILK|", rows2[1])
        print("FICHE_SON|", rows2[-1])
    except Exception as e:
        print("XLSX_HATA|", repr(e)[:300])

    print("== AMB 0082 ozet ==")
    print("HB|", frappe.db.get_value("Item", "AMB 0082", "has_batch_no"))
    q = frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0]
    print("RP_OPEN|", q)
    print("DONE|", frappe.utils.now())