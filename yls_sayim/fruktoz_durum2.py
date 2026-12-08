import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== PI/PR kayıtları (YHM 0004) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, p.supplier, c.qty, c.rate, c.amount
               FROM `tabPurchase Invoice Item` c JOIN `tabPurchase Invoice` p ON p.name=c.parent
               WHERE c.item_code='YHM 0004' AND p.docstatus=1 ORDER BY p.posting_date DESC LIMIT 10""",
            as_dict=True):
        print(" PRI|", r)
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, c.qty, c.rate, c.amount FROM `tabPurchase Receipt Item` c
               JOIN `tabPurchase Receipt` p ON p.name=c.parent
               WHERE c.item_code='YHM 0004' AND p.docstatus=1 ORDER BY p.posting_date DESC LIMIT 8""",
            as_dict=True):
        print(" PRR|", r)

    print("== Tarihsel yüksek rate'li SLE (ilk 30) ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, voucher_type, actual_qty, incoming_rate, valuation_rate,
                      is_cancelled, creation
               FROM `tabStock Ledger Entry` WHERE item_code='YHM 0004'
                 AND (ABS(incoming_rate)>100 OR ABS(valuation_rate)>100)
               ORDER BY creation ASC LIMIT 30""", as_dict=True):
        print(" HR|", r)

    print("== Son ~4 saat global aktivite (08:00+ UTC) ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, stock_entry_type, owner, creation FROM `tabStock Entry`
               WHERE creation >= '2026-10-02 07:30:00' ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print(" SE|", r)
    for r in frappe.db.sql(
            """SELECT name, docstatus, owner, creation FROM `tabStock Reconciliation`
               WHERE creation >= '2026-10-02 07:30:00' ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print(" RC|", r)
    for r in frappe.db.sql(
            """SELECT name, item, owner, modified FROM `tabBOM` WHERE modified >= '2026-10-02 07:30:00'
               ORDER BY modified DESC LIMIT 10""", as_dict=True):
        print(" BM|", r)

    print("== Açık taslaklar (son 24h) ==")
    for r in frappe.db.sql(
            """SELECT name, stock_entry_type, owner, creation FROM `tabStock Entry`
               WHERE docstatus=0 AND creation >= '2026-10-01 12:00:00' ORDER BY creation DESC LIMIT 15""",
            as_dict=True):
        print(" DR|", r)

    print("== YHM 0004 BOM satırları: 8009 dışı fiyatlılar ==")
    for r in frappe.db.sql(
            """SELECT bi.parent, bi.rate, bi.amount, b.modified FROM `tabBOM Item` bi
               JOIN `tabBOM` b ON b.name=bi.parent
               WHERE bi.item_code='YHM 0004' AND ABS(COALESCE(bi.rate,0) - 8009) > 1
               ORDER BY b.modified DESC LIMIT 20""", as_dict=True):
        print(" BX|", r)
    print("(8009 dışı satır yoksa hepsi 8009)")