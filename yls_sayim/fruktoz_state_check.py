import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) Fruktoz girişi (MAT-STE-2026-00737) ==")
    for r in frappe.db.sql(
            """SELECT s.name, s.docstatus, s.amended_from, s.modified, s.modified_by,
                      d.item_code, d.qty, d.basic_rate, d.amount
               FROM `tabStock Entry` s JOIN `tabStock Entry Detail` d ON d.parent = s.name
               WHERE s.name = 'MAT-STE-2026-00737'""", as_dict=True):
        print("  ", r)
    print("  successor:", frappe.db.exists("Stock Entry", {"amended_from": "MAT-STE-2026-00737"}))

    print("== 2) YHM 0004 stok ==")
    print("  BIN:", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='YHM 0004' AND actual_qty != 0""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, valuation_rate
               FROM `tabStock Ledger Entry`
               WHERE item_code='YHM 0004' AND is_cancelled=0 ORDER BY creation DESC LIMIT 4""",
            as_dict=True):
        print("  SLE:", r)

    print("== 3) BOM fruktoz ==")
    print("  dagilim:", frappe.db.sql(
        """SELECT ROUND(bi.rate,2) rate, COUNT(*) n FROM `tabBOM Item` bi
           JOIN `tabBOM` b ON b.name=bi.parent WHERE bi.item_code='YHM 0004' AND b.docstatus=1
           GROUP BY ROUND(bi.rate,2)""", as_dict=True))
    print("  0019-002:", frappe.db.sql(
        """SELECT qty, rate, amount FROM `tabBOM Item`
           WHERE parent='BOM-YMM 0019-002' AND item_code='YHM 0004'""", as_dict=True))

    print("== 4) Son değişiklikler (bugün 11:30+) ==")
    for label, q in [
        ("SE", """SELECT name, docstatus, owner, modified FROM `tabStock Entry`
                  WHERE modified >= '2026-10-02 11:30:00' ORDER BY modified DESC LIMIT 8"""),
        ("RECO", """SELECT name, docstatus, owner, modified FROM `tabStock Reconciliation`
                    WHERE modified >= '2026-10-02 11:30:00' ORDER BY modified DESC LIMIT 8"""),
        ("BOM", """SELECT name, modified, modified_by FROM `tabBOM`
                   WHERE modified >= '2026-10-02 11:30:00' ORDER BY modified DESC LIMIT 8"""),
    ]:
        rows = frappe.db.sql(q, as_dict=True)
        print(f"  {label}:", rows if rows else "yok")
    try:
        v = frappe.db.sql(
            """SELECT ref_doctype, docname, owner, creation FROM `tabVersion`
               WHERE creation >= '2026-10-02 11:30:00' ORDER BY creation DESC LIMIT 12""",
            as_dict=True)
        print("  VERS:", v if v else "yok")
    except Exception as e:
        print("  VERS ERR:", repr(e)[:100])

    print("== 5) YHM 0004 taslak ==")
    print("  SE:", frappe.db.sql(
        """SELECT DISTINCT p.name FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p
           ON p.name=c.parent WHERE c.item_code='YHM 0004' AND p.docstatus=0""", as_dict=True))
    print("  RECO:", frappe.db.sql(
        """SELECT DISTINCT p.name FROM `tabStock Reconciliation Item` c
           JOIN `tabStock Reconciliation` p ON p.name=c.parent
           WHERE c.item_code='YHM 0004' AND p.docstatus=0""", as_dict=True))
    print("DONE")