import frappe
import json
import inspect


def _uses(batch):
    return frappe.db.sql(
        """SELECT sabb.name sabb, sabb.voucher_type vt, sabb.voucher_no vn, sabb.docstatus ds,
                  sabb.type_of_transaction tt, sabb.creation cr, sbe.qty q, sbe.warehouse w
           FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.batch_no=%s ORDER BY sabb.creation""", batch, as_dict=True)


def execute():
    print("NOW|", frappe.utils.now())
    d750 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00750")
    d698 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00698")
    wo374 = frappe.get_doc("Work Order", "MFG-WO-2026-00374")

    # 0) Dump
    dump = {"750": d750.as_dict(), "698": d698.as_dict(), "wo374": wo374.as_dict()}
    open("/tmp/ymm_ops_dump.json", "w").write(json.dumps(dump, default=str, indent=1))
    print("DUMP| yazildi /tmp/ymm_ops_dump.json")

    # 1) 749-1 naming ornegi
    print("749-1|", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00749-1",
          ["amended_from", "naming_series", "posting_date", "owner"], as_dict=True))
    print("750amend|", frappe.db.sql(
        "SELECT name, docstatus FROM `tabStock Entry` WHERE amended_from='MAT-STE-2026-00750'", as_dict=True))

    # 2) 750 detay
    print("== 750 ==")
    print("750| ds:", d750.docstatus, "| pd:", d750.posting_date, "pt:", d750.posting_time,
          "| set_pt:", d750.set_posting_time, "| WO:", d750.work_order, "| cmp:", d750.company)
    for r in d750.items:
        print("  ROW|", r.idx, r.item_code, "|", r.qty, r.uom, "| s:", r.s_warehouse, "| t:", r.t_warehouse,
              "| fg:", r.is_finished_item, "| bundle:", r.serial_and_batch_bundle,
              "| usef:", r.use_serial_batch_fields, "| rate:", r.basic_rate)
        if r.serial_and_batch_bundle:
            bb = frappe.get_doc("Serial and Batch Bundle", r.serial_and_batch_bundle)
            print("      B|", bb.name, "ds:", bb.docstatus, "tt:", bb.type_of_transaction)
            for e in bb.entries:
                print("        E|", e.batch_no, "|", e.qty, "|", e.warehouse)

    # 3) Batch durumlari + TUM kullanimlar
    BEKLENEN = {"2026/8": 5.5, "YMM 0012-2026/7": 14.5, "YMM 0012-2026/9": 7.5,
                "YMM 0020-2026/7": 81.5, "YMM 0020-2026/8": 37.5, "YMM 0020-2026/9": 81.0}
    print("== DURUM ==")
    for b, exp in BEKLENEN.items():
        bq = frappe.db.get_value("Batch", b, "batch_qty") or 0
        ok = "OK" if abs(bq - exp) < 0.001 else "FARKLI!"
        print(f"  {b} | qty: {bq} | beklenen: {exp} | {ok}")

    print("== TUM KULLANIMLAR (kritik 6 parti) ==")
    for b in ["2026/8", "YMM 0012-2026/7", "YMM 0012-2026/9",
              "YMM 0020-2026/7", "YMM 0020-2026/8", "YMM 0020-2026/9"]:
        print(" --", b)
        for u in _uses(b):
            print("   ", u["sabb"], "|", u["vt"], u["vn"], "| ds:", u["ds"], "|", u["tt"],
                  "| qty:", u["q"], "|", u["cr"])

    print("== 698 ==")
    print("698| ds:", d698.docstatus, "| pd:", d698.posting_date, "| type:", d698.stock_entry_type)
    for r in d698.items:
        bb = frappe.get_doc("Serial and Batch Bundle", r.serial_and_batch_bundle)
        print("  ROW|", r.idx, r.item_code, r.qty, "bundle:", bb.name, "ds:", bb.docstatus)
        for e in bb.entries:
            print("    E|", e.batch_no, "|", e.qty)

    # 4) 698 iptal simulasyonu (simdiki durumla): hangi parti negatife duser
    print("== 698 IPTAL SIMULASYONU (mevcut durum) ==")
    for r in d698.items:
        bb = frappe.get_doc("Serial and Batch Bundle", r.serial_and_batch_bundle)
        for e in bb.entries:
            cur = frappe.db.get_value("Batch", e.batch_no, "batch_qty") or 0
            sonra = cur - e.qty
            flag = "NEGATIF!" if sonra < -0.0001 else "OK"
            print(f"  {e.batch_no} | katki: {e.qty} | simdi: {cur} | iptal sonrasi: {sonra} | {flag}")

    # 5) WO374
    print("WO374|", wo374.status, "| ds:", wo374.docstatus, "| qty:", wo374.qty, "| produced:", wo374.produced_qty)
    for r in wo374.required_items:
        print("  RI|", r.item_code, "| req:", r.required_qty, "| consumed:", r.consumed_qty)
    for se in frappe.db.sql("SELECT name, docstatus FROM `tabStock Entry` WHERE work_order='MFG-WO-2026-00374'", as_dict=True):
        print("  SE|", se)

    # 6) Gelecek tarihli SLE var mi
    for kod in ("YMM 0012", "YMM 0020", "YMM 0018"):
        n = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
             WHERE item_code=%s AND posting_date > '2026-10-03' AND is_cancelled=0""", kod)[0][0]
        print("FUTURE_SLE|", kod, n)

    # 7) Kaynak kod: cancel davranisi
    from erpnext.stock.doctype.serial_and_batch_bundle.serial_and_batch_bundle import SerialandBatchBundle as SBB
    print("== SBB.check_future_entries_exists ==")
    print(inspect.getsource(SBB.check_future_entries_exists))
    print("== SBB.get_batchwise_available_qty ==")
    print(inspect.getsource(SBB.get_batchwise_available_qty))

    # 8) PROBE: amend kopyasi (rollback edilecek)
    print("== PROBE amend ==")
    try:
        d = frappe.copy_doc(d750)
        d.amended_from = "MAT-STE-2026-00750"
        d.docstatus = 0
        d.flags.ignore_permissions = True
        try:
            d.insert(ignore_permissions=True)
            print("PROBE_INS| name:", d.name, "| amended_from:", d.amended_from)
            for r in d.items:
                print("  PR|", r.idx, r.item_code, r.qty, "| bundle:", r.serial_and_batch_bundle)
                if r.serial_and_batch_bundle:
                    bb = frappe.get_doc("Serial and Batch Bundle", r.serial_and_batch_bundle)
                    print("     PB|", bb.name, "ds:", bb.docstatus, "|", bb.voucher_type, bb.voucher_no)
                    for e in bb.entries:
                        print("        PE|", e.batch_no, e.qty)
        except Exception as e:
            print("PROBE_INS_ERR|", repr(e)[:400])
    except Exception as e:
        print("PROBE_ERR|", repr(e)[:400])
    finally:
        frappe.db.rollback()
        print("PROBE_ROLLBACK| yapildi")
    print("POST| 750-1 var mi:", frappe.db.exists("Stock Entry", "MAT-STE-2026-00750-1"),
          "| 751 var mi:", frappe.db.exists("Stock Entry", "MAT-STE-2026-00751"))
    print("DONE|", frappe.utils.now())