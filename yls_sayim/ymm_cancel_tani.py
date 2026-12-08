import frappe


def dump_se(name):
    if not frappe.db.exists("Stock Entry", name):
        print("SE_YOK|", name)
        return None
    d = frappe.get_doc("Stock Entry", name)
    print(f"== SE {d.name} | ds={d.docstatus} | {d.stock_entry_type} | WO={d.work_order} | pd={d.posting_date} | owner={d.owner} | cr={d.creation}")
    print(f"   val: in={d.total_incoming_value} out={d.total_outgoing_value} diff={d.value_difference}")
    for it in d.items:
        print(f"   IT|{it.idx}|{it.item_code}|{it.qty} {it.uom}|s={it.s_warehouse}|t={it.t_warehouse}|batch={it.batch_no}|sabb={it.serial_and_batch_bundle}|rate={it.basic_rate}")
        if it.serial_and_batch_bundle:
            for e in frappe.db.sql(
                    "SELECT batch_no,qty,warehouse FROM `tabSerial and Batch Entry` WHERE parent=%s ORDER BY idx",
                    it.serial_and_batch_bundle, as_dict=True):
                print("      SABE|", e["batch_no"], "|", e["qty"], "|", e["warehouse"])
    return d


def execute():
    print("NOW|", frappe.utils.now())

    print()
    print("###### 1) BUGUN (03.10) OLUSTURULAN SE'LER ######")
    for r in frappe.db.sql(
            "SELECT name FROM `tabStock Entry` WHERE creation >= '2026-10-03 00:00:00' ORDER BY creation",
            pluck=True):
        dump_se(r)

    print()
    print("###### 2) SON NUMARALAR 740-770 ######")
    for r in frappe.db.sql(
            """SELECT name, docstatus, stock_entry_type, work_order, posting_date, owner, creation
               FROM `tabStock Entry`
               WHERE name LIKE 'MAT-STE-2026-0074%' OR name LIKE 'MAT-STE-2026-0075%'
                  OR name LIKE 'MAT-STE-2026-0076%' OR name LIKE 'MAT-STE-2026-0077%'
               ORDER BY name""", as_dict=True):
        print("  ", r)

    print()
    print("###### 3) 698 DETAY ######")
    dump_se("MAT-STE-2026-00698")

    print()
    print("###### 4) 750 (varyantlar dahil) ######")
    found = frappe.db.sql(
        """SELECT name FROM `tabStock Entry`
           WHERE name LIKE 'MAT-STE-2026-00750%' OR amended_from LIKE 'MAT-STE-2026-00750%'""",
        pluck=True)
    if found:
        for nm in found:
            dump_se(nm)
    else:
        print("  750 bulunamadi - 749/751 civari:")
        for r in frappe.db.sql(
                """SELECT name, docstatus, stock_entry_type, work_order, creation FROM `tabStock Entry`
                   WHERE name LIKE 'MAT-STE-2026-00749%' OR name LIKE 'MAT-STE-2026-00751%'""", as_dict=True):
            print("  ", r)

    for kod in ("YMM 0012", "YMM 0020"):
        print()
        print("=" * 72)
        print("###### ITEM", kod, "######")
        print("BIN|", frappe.db.sql(
            "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s",
            kod, as_dict=True))
        print("BATCH|")
        for b in frappe.db.sql(
                "SELECT name, batch_qty, manufacturing_date, creation FROM `tabBatch` WHERE item=%s ORDER BY creation",
                kod, as_dict=True):
            n = frappe.db.sql("SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE batch_no=%s",
                              b["name"])[0][0]
            print("  ", b["name"], "| qty:", b["batch_qty"], "| mfg:", b["manufacturing_date"],
                  "| cr:", b["creation"], "| sabb_use:", n)
        print("SLE| (son 40)")
        for r in frappe.db.sql(
                """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction,
                          warehouse, batch_no, is_cancelled, creation
                   FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY creation DESC LIMIT 40""",
                kod, as_dict=True):
            print("  ", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
                  "| qty:", r["actual_qty"], "->", r["qty_after_transaction"],
                  "| wh:", (r["warehouse"] or "")[:22], "| batch:", r["batch_no"],
                  "| iptal:", r["is_cancelled"])
        print("SABB-USE| (son 50)")
        for r in frappe.db.sql(
                """SELECT sabb.voucher_type AS vt, sabb.voucher_no AS vn, sabb.type_of_transaction AS tt,
                          sabb.docstatus AS ds, sabb.creation AS cr, sbe.batch_no AS b, sbe.qty AS q,
                          sbe.warehouse AS w
                   FROM `tabSerial and Batch Entry` sbe
                   JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
                   WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 50""", kod, as_dict=True):
            print("  ", r)

    print()
    print("###### 5) DRAFT SE'ler (YMM satirli) ######")
    for kod in ("YMM 0012", "YMM 0020"):
        for r in frappe.db.sql(
                """SELECT p.name AS n, p.stock_entry_type AS t, p.work_order AS wo, p.owner AS o,
                          p.creation AS cr, c.qty AS q, c.s_warehouse AS s, c.t_warehouse AS tw,
                          c.batch_no AS b
                   FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
                   WHERE c.item_code=%s AND p.docstatus=0 ORDER BY p.creation DESC LIMIT 30""",
                kod, as_dict=True):
            print("  ", r)

    print()
    print("###### 6) WO'lar (>= 02.10 olusturulan/degisen) ######")
    for r in frappe.db.sql(
            """SELECT name, production_item, status, docstatus, qty, produced_qty, bom_no, creation, modified
               FROM `tabWork Order` WHERE creation >= '2026-10-02' OR modified >= '2026-10-02'
               ORDER BY creation DESC LIMIT 50""", as_dict=True):
        print("  ", r)

    print()
    print("###### 7) YMM 0012/0020 kullanan BOM'lar + WO'lar ######")
    fgs = frappe.db.sql(
        """SELECT DISTINCT b.item FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code IN ('YMM 0012','YMM 0020') AND b.docstatus=1""", pluck=True)
    print("  FG:", fgs)
    for fg in fgs:
        for r in frappe.db.sql(
                """SELECT name, status, docstatus, qty, produced_qty, creation, modified
                   FROM `tabWork Order` WHERE production_item=%s ORDER BY creation DESC LIMIT 15""",
                fg, as_dict=True):
            print("  WO|", fg, "|", r)

    print()
    print("###### 8) 698 IPTAL UYGUNLUK ######")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00698")
    for it in d.items:
        if it.serial_and_batch_bundle:
            for e in frappe.db.sql(
                    "SELECT batch_no, qty, warehouse FROM `tabSerial and Batch Entry` WHERE parent=%s ORDER BY idx",
                    it.serial_and_batch_bundle, as_dict=True):
                cur = frappe.db.get_value("Batch", e["batch_no"], "batch_qty") or 0
                durum = "SORUN VAR" if (cur - e["qty"]) < 0 else "OK"
                print(f"  {e['batch_no']} | 698 katkisi: {e['qty']} | simdi: {cur} | iptal sonrasi: {cur - e['qty']} | {durum}")

    print()
    print("###### 9) 698'e bagli amendment var mi ######")
    print("  ", frappe.db.sql(
        "SELECT name, docstatus FROM `tabStock Entry` WHERE amended_from='MAT-STE-2026-00698'",
        as_dict=True))
    print("DONE|", frappe.utils.now())