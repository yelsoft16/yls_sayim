import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) REPOST KUYRUGU TEMIZLE ==")
    qs = frappe.db.sql("""SELECT name, item_code FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress') ORDER BY creation""", as_dict=True)
    print("QUEUED_N|", len(qs))
    for q in qs:
        doc = frappe.get_doc("Repost Item Valuation", q.name)
        try:
            doc.repost_now()
            frappe.db.commit()
            st = frappe.db.get_value("Repost Item Valuation", q.name, "status")
            print("REPOST|", q.name, "|", q.item_code, "| ->", st)
        except Exception as e:
            frappe.db.rollback()
            print("REPOST_FAIL|", q.name, "|", repr(e)[:250])
    left = frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0]
    print("KALAN_QUEUE|", left)

    print()
    print("== 2) MME 0001 / MME 0003 BOM'larinda YRD 0048 var mi? ==")
    for kod in ("MME 0001", "MME 0003"):
        rs = frappe.db.sql("""SELECT bi.item_code, bi.qty, bi.uom, b.name bn, b.docstatus
            FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
            WHERE b.item=%s AND b.docstatus=1 ORDER BY b.creation DESC""", (kod,), as_dict=True)
        has = [r for r in rs if r.item_code == "YRD 0048"]
        print(f"BOMKONTROL| {kod} | toplam_satir={len(rs)} | YRD0048_satir={len(has)} | {[(r.bn, r.qty) for r in has]}")
        for r in rs[:12]:
            print("   |", r.item_code, r.qty, r.uom, "|", r.bn)

    print()
    print("== 3) MME 0001/0003 uretiminde YRD 0048 tuketimi (tum zamanlar) ==")
    n = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Entry Detail` d
        JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='YRD 0048' AND se.docstatus=1
          AND se.name IN (SELECT parent FROM `tabStock Entry Detail`
              WHERE item_code IN ('MME 0001','MME 0003') AND t_warehouse != '')""")[0][0]
    print("MME0001_0003_YRD0048_SATIR|", n)

    print()
    print("== 4) AMB 0082 FINAL ==")
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
        WHERE item_code='AMB 0082' AND actual_qty != 0""", as_dict=True):
        print("BIN|", dict(r))
    for r in frappe.db.sql("SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE item='AMB 0082' ORDER BY name", as_dict=True):
        print("BATCH|", dict(r))
    last = frappe.db.sql("""SELECT actual_qty, qty_after_transaction, stock_value, posting_date FROM `tabStock Ledger Entry`
        WHERE item_code='AMB 0082' AND is_cancelled=0 ORDER BY creation DESC LIMIT 1""", as_dict=True)
    print("SLE_LAST|", dict(last[0]) if last else None)
    print("HB|", frappe.db.get_value("Item", "AMB 0082", "has_batch_no"))
    sabb = frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code='AMB 0082' AND sabb.docstatus=1 AND IFNULL(sabb.is_cancelled,0)=0""", as_dict=True)
    for r in sabb:
        print("SABB|", dict(r))

    print()
    print("== 5) YRD 0048 BATCH BAZLI <=25.09 (ozet) ==")
    for r in frappe.db.sql("""SELECT sle.batch_no, ROUND(SUM(-sle.actual_qty),4) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code='YRD 0048' AND sle.is_cancelled=0 AND sle.actual_qty<0 AND sle.posting_date <= '2026-09-25'
        GROUP BY sle.batch_no ORDER BY sle.batch_no""", as_dict=True):
        print("B|", r.batch_no or "(yok)", "|", r.q, "| n=", r.n)

    print("DONE|", frappe.utils.now())