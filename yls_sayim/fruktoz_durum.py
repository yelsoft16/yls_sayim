import frappe


def execute():
    print("NOW|", frappe.utils.now())

    # ============ 1) MAT-STE-2026-00737 GÜNCEL DURUM ============
    print("== 1) SE 00737 ==")
    se = frappe.get_doc("Stock Entry", "MAT-STE-2026-00737")
    print("HDR|", se.docstatus, "|", se.stock_entry_type, "| owner:", se.owner,
          "| modified:", se.modified, "| modified_by:", se.modified_by,
          "| amended_from:", se.amended_from)
    for d in se.items:
        print(" IT|", d.item_code, d.qty, "rate:", d.basic_rate, "amt:", d.amount,
              "| batch:", d.batch_no, "| sabb:", d.serial_and_batch_bundle, "| wh:", d.t_warehouse)
    for c in frappe.get_all("Comment",
                            filters={"reference_doctype": "Stock Entry", "reference_name": "MAT-STE-2026-00737"},
                            fields=["creation", "owner", "comment_type", "content"],
                            order_by="creation desc", limit=10):
        print(" CM|", str(c["creation"])[:16], c["owner"], c["comment_type"], (c["content"] or "")[:150])
    for v in frappe.get_all("Version",
                            filters={"ref_doctype": "Stock Entry", "docname": "MAT-STE-2026-00737"},
                            fields=["creation", "owner"], order_by="creation desc", limit=8):
        print(" VER|", v)
    am = frappe.get_all("Stock Entry", filters={"amended_from": "MAT-STE-2026-00737"},
                        fields=["name", "docstatus", "creation", "owner"])
    print("AMENDED_TO|", am)

    # ============ 2) YHM 0004 STOK ============
    print("== 2) YHM 0004 ==")
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='YHM 0004'",
        as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, incoming_rate, valuation_rate,
                      qty_after_transaction, is_cancelled, creation
               FROM `tabStock Ledger Entry` WHERE item_code='YHM 0004'
               ORDER BY creation DESC LIMIT 12""", as_dict=True):
        print(" SLE|", r)
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='YHM 0004' ORDER BY creation DESC LIMIT 8",
        as_dict=True))
    print("YUKSEK_RATE|", frappe.db.sql(
        """SELECT posting_date, voucher_no, actual_qty, incoming_rate FROM `tabStock Ledger Entry`
           WHERE item_code='YHM 0004' AND ABS(incoming_rate) > 100 AND is_cancelled=0""", as_dict=True))

    # ============ 3) SON 24 SAAT: YHM 0004 BELGELERİ ============
    print("== 3) ACTIVITY (son 24h, YHM 0004) ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Purchase Receipt", "Purchase Receipt Item")]:
        rows = frappe.db.sql(
            f"""SELECT DISTINCT p.name, p.docstatus, p.owner, p.creation, p.modified, p.amended_from
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='YHM 0004' AND p.modified >= '2026-10-01 15:00:00'
                ORDER BY p.modified DESC LIMIT 20""", as_dict=True)
        for r in rows:
            print(f" {dt}|", r)
    print("DRAFTS|", frappe.db.sql(
        """SELECT DISTINCT p.name, p.owner, p.creation FROM `tabStock Entry Detail` c
           JOIN `tabStock Entry` p ON p.name=c.parent
           WHERE c.item_code='YHM 0004' AND p.docstatus=0""", as_dict=True))

    # ============ 4) GENEL SON AKTİVİTE ============
    print("== 4) Son SE/RECO (modified >= dün 17:00) ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, stock_entry_type, owner, creation, modified
               FROM `tabStock Entry` WHERE modified >= '2026-10-01 17:00:00'
               ORDER BY modified DESC LIMIT 20""", as_dict=True):
        print(" SE|", r)
    for r in frappe.db.sql(
            """SELECT name, docstatus, owner, creation, modified
               FROM `tabStock Reconciliation` WHERE modified >= '2026-10-01 17:00:00'
               ORDER BY modified DESC LIMIT 20""", as_dict=True):
        print(" RECO|", r)

    # ============ 5) HATA LOGU ============
    print("== 5) ERROR LOG (son 24h) ==")
    for r in frappe.db.sql(
            """SELECT creation, method, LEFT(error, 300) e FROM `tabError Log`
               WHERE creation >= '2026-10-01 15:00:00' ORDER BY creation DESC LIMIT 8""", as_dict=True):
        print(" ERR|", r)

    # ============ 6) REPOST KUYRUĞU ============
    print("== 6) RIV ==")
    for r in frappe.db.sql(
            """SELECT name, status, item_code, voucher_no, creation FROM `tabRepost Item Valuation`
               WHERE creation >= '2026-10-01 12:00:00' ORDER BY creation DESC LIMIT 12""", as_dict=True):
        print(" RIV|", r)

    # ============ 7) BOM SON DEĞİŞİKLİKLER ============
    print("== 7) BOM/modified (Oct) ==")
    for r in frappe.db.sql(
            """SELECT name, item, modified, modified_by FROM `tabBOM`
               WHERE modified >= '2026-10-01 00:00:00' ORDER BY modified DESC LIMIT 12""", as_dict=True):
        print(" BOM|", r)
    print("BOM19|", frappe.db.sql(
        """SELECT bi.rate, bi.amount, b.modified FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.parent='BOM-YMM 0019-002' AND bi.item_code='YHM 0004'""", as_dict=True))

    # ============ 8) ITEM KARTI ============
    print("== 8) Item ==")
    print("CARD|", frappe.db.get_value("Item", "YHM 0004",
        ["last_purchase_rate", "valuation_rate", "modified", "modified_by"], as_dict=True))
    for r in frappe.db.sql(
            """SELECT creation, owner FROM `tabVersion` WHERE ref_doctype='Item' AND docname='YHM 0004'
               ORDER BY creation DESC LIMIT 5""", as_dict=True):
        print(" IVER|", r)