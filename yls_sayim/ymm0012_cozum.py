import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== A) 12:16:08 SONRASI HATALAR")
    rows = frappe.db.sql(
        """SELECT creation, method, LEFT(REPLACE(error, '\\n', ' | '), 1800) e
           FROM `tabError Log` WHERE creation > '2026-09-28 12:16:08'
           ORDER BY creation DESC LIMIT 15""", as_dict=True)
    for r in rows:
        print("E|", r["creation"], "|", (r["method"] or "")[:70])
        print("   ", r["e"][:500])

    print("== B) YMM 0012 PARTILERI (tam)")
    for r in frappe.db.sql(
            """SELECT name, batch_id, item, batch_qty, disabled, creation, owner
               FROM `tabBatch` WHERE item='YMM 0012' ORDER BY creation""", as_dict=True):
        print("  B|", r)

    print("== B2) '2026/9' TAM SATIR")
    for r in frappe.db.sql("SELECT * FROM `tabBatch` WHERE name='2026/9'", as_dict=True):
        print("  X|", r)

    print("== B3) GLOBAL batch_id MUKERRER")
    for r in frappe.db.sql(
            """SELECT batch_id, COUNT(*) c, GROUP_CONCAT(name) adlar FROM `tabBatch`
               GROUP BY batch_id HAVING c>1 LIMIT 20""", as_dict=True):
        print("  D|", r)
    for r in frappe.db.sql(
            "SELECT name, batch_id, item FROM `tabBatch` WHERE name != batch_id LIMIT 20", as_dict=True):
        print("  ND|", r)

    print("== C) PARTI KULLANIMLARI")
    for bn in ["2026/9", "2026/8", "YMM 0012-2026/9", "YMM 0012-2026/8", "YMM 0012-2026/7", "2025/1"]:
        q = frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.docstatus, sbe.qty
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no=%s""", bn, as_dict=True)
        print(f"  USE[{bn}]|", q)

    print("== D) BUGUN OLUSTURULAN BATCHLER")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, creation, owner FROM `tabBatch`
               WHERE creation >= '2026-09-28 00:00:00' ORDER BY creation DESC LIMIT 30""", as_dict=True):
        print("  N|", r)

    print("== E) STE-00694 DURUM")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00694")
    print("  HDR| ds=", d.docstatus, "| purpose=", d.purpose, "| modified=", d.modified)
    for r in d.items:
        print("  ROW|", r.item_code, r.qty, r.uom, "| s=", r.s_warehouse, "| t=", r.t_warehouse,
              "| sab=", getattr(r, "serial_and_batch_bundle", None))
    sab = frappe.db.sql(
        """SELECT name, docstatus, total_qty FROM `tabSerial and Batch Bundle`
           WHERE voucher_no='MAT-STE-2026-00694'""", as_dict=True)
    for s in sab:
        print("  SABB|", s)
        for e in frappe.db.sql(
                "SELECT batch_no, qty FROM `tabSerial and Batch Entry` WHERE parent=%s ORDER BY idx",
                s["name"], as_dict=True):
            print("    E|", e)

    print("== F) API REQUEST LOG 12:00+")
    try:
        cols = [c[0] for c in frappe.db.sql("SHOW COLUMNS FROM `tabAPI Request Log`")]
        print("  KOLONLAR|", cols)
        for r in frappe.db.sql(
                """SELECT creation, status, url FROM `tabAPI Request Log`
                   WHERE creation >= '2026-09-28 12:00:00' ORDER BY creation DESC LIMIT 40""",
                as_dict=True):
            print("  L|", r["creation"], "|", r["status"], "|", (r["url"] or "")[:130])
    except Exception as e:
        print("  LOG_HATA|", repr(e))

    print("== G) SIMULASYON: mevcut partilerle is_serial_batch_no_exists")
    try:
        from erpnext.stock.serial_batch_bundle import is_serial_batch_no_exists
        for bn in ["2026/9", "YMM 0012-2026/9", "2026/8"]:
            try:
                is_serial_batch_no_exists("YMM 0012", "Inward", batch_no=bn)
                print("  SIM|", bn, "-> OK (mevcut partiyi kabul etti)")
            except Exception as e:
                print("  SIM|", bn, "-> HATA:", repr(e)[:220])
    except Exception as e:
        print("  SIM_IMPORT_HATA|", repr(e))

    print("== H) BATCH LISTE SIMULASYONU (dialog aramasi)")
    try:
        l1 = frappe.get_list("Batch", filters={"item": "YMM 0012"}, fields=["name", "batch_qty"], limit_page_length=0)
        print("  LISTE|", [x["name"] for x in l1])
        l2 = frappe.get_list("Batch", filters={"item": "YMM 0012", "name": ["like", "%2026/9%"]}, fields=["name"])
        print("  ARAMA_2026_9|", [x["name"] for x in l2])
    except Exception as e:
        print("  LISTE_HATA|", repr(e))