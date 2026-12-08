import frappe

def sabb_rows(vn):
    return frappe.db.sql(
        """SELECT sabb.name sabb, sabb.docstatus ds, sabb.type_of_transaction tt, sabb.creation cr,
                  sbe.idx ix, sbe.batch_no b, sbe.qty q, sbe.warehouse w
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sabb.voucher_type='Stock Entry' AND sabb.voucher_no=%s
           ORDER BY sabb.creation, sbe.idx""", vn, as_dict=True)

def dump(name):
    if not frappe.db.exists("Stock Entry", name):
        print("YOK|", name)
        return
    d = frappe.get_doc("Stock Entry", name)
    print(f"== {name} | ds={d.docstatus} | {d.stock_entry_type} | WO={d.work_order} | pd={d.posting_date} pt={d.posting_time} "
          f"| owner={d.owner} | cr={d.creation} | amended_from={d.amended_from} | set_pt={d.set_posting_time}")
    for it in d.items:
        print(f"   IT|{it.idx}|{it.item_code}|q={it.qty}|uom={it.uom}|s={it.s_warehouse}|t={it.t_warehouse}"
              f"|fg={it.is_finished_item}|scrap={it.is_scrap_item}|batch={it.batch_no}|usef={it.use_serial_batch_fields}"
              f"|bundle={it.serial_and_batch_bundle}|rate={it.basic_rate}|amt={it.amount}|azv={it.allow_zero_valuation_rate}")
    for r in sabb_rows(name):
        print("   SB|", r["sabb"], "| ds", r["ds"], "|", r["tt"], "|", r["b"], "|", r["q"], "|", r["w"], "|", r["cr"])


def execute():
    print("NOW|", frappe.utils.now())

    print()
    print("###### A) ERROR LOG (bugun) ######")
    for r in frappe.db.sql(
            """SELECT creation, method, LEFT(REPLACE(error,'\n',' | '),260) e
               FROM `tabError Log` WHERE creation >= '2026-10-02' ORDER BY creation DESC LIMIT 25""",
            as_dict=True):
        print("  E|", r["creation"], "|", r["method"], "|", r["e"])

    print()
    print("###### B) SE DÖKÜMLERİ ######")
    for nm in ["MAT-STE-2026-00697", "MAT-STE-2026-00698", "MAT-STE-2026-00700",
               "MAT-STE-2026-00739", "MAT-STE-2026-00740", "MAT-STE-2026-00747", "MAT-STE-2026-00750"]:
        dump(nm)
        print()

    print("###### C) 750 TÜREVLERİ ######")
    print("  750-1?:", frappe.db.exists("Stock Entry", "MAT-STE-2026-00750-1"))
    for r in frappe.db.sql("SELECT name, docstatus, amended_from, creation FROM `tabStock Entry` WHERE amended_from='MAT-STE-2026-00750'", as_dict=True):
        print("  ", r)
    print("  ds0 bundles for 750:")
    for r in frappe.db.sql(
            """SELECT name, docstatus, type_of_transaction, creation FROM `tabSerial and Batch Bundle`
               WHERE voucher_type='Stock Entry' AND voucher_no='MAT-STE-2026-00750' ORDER BY creation""", as_dict=True):
        print("   B|", r)

    print()
    print("###### D) PARTİ DURUMLARI (güncel) ######")
    BATCHES = ["2026/8", "YMM 0012-2026/7", "YMM 0012-2026/9",
               "YMM 0020-2026/7", "YMM 0020-2026/8", "YMM 0020-2026/9",
               "YMM 0018-2026/7", "YMM 0018-2026/8", "YMM 0018-2026/9"]
    for b in BATCHES:
        d = frappe.db.get_value("Batch", b, ["item", "batch_qty", "manufacturing_date"], as_dict=True)
        print("  ", b, "|", d)
        for u in frappe.db.sql(
                """SELECT sabb.voucher_no vn, sabb.docstatus ds, sabb.type_of_transaction tt, sbe.qty q,
                          sabb.creation cr
                   FROM `tabSerial and Batch Entry` sbe
                   JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
                   WHERE sbe.batch_no=%s ORDER BY sabb.creation""", b, as_dict=True):
            print("       U|", u)
    print("  BIN:")
    for kod in ["YMM 0012", "YMM 0020", "YMM 0018"]:
        print("   ", kod, "->", frappe.db.sql(
            "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code=%s AND actual_qty!=0", kod, as_dict=True))

    print()
    print("###### E) WO 354/370/371/374 ######")
    for wo in ["MFG-WO-2026-00354", "MFG-WO-2026-00370", "MFG-WO-2026-00371", "MFG-WO-2026-00374"]:
        d = frappe.db.get_value("Work Order", wo, ["production_item", "qty", "produced_qty", "status",
                                                   "docstatus", "bom_no", "creation", "modified"], as_dict=True)
        print("  ", wo, "->", d)

    print()
    print("###### F) BU ÜRÜNLERDE TASLAK (ds=0) SE'ler ######")
    for kod in ["YMM 0012", "YMM 0020", "YMM 0018"]:
        for r in frappe.db.sql(
                """SELECT DISTINCT p.name n, p.stock_entry_type t, p.work_order wo, p.owner o, p.creation cr
                   FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
                   WHERE c.item_code=%s AND p.docstatus=0 ORDER BY p.creation DESC LIMIT 20""",
                kod, as_dict=True):
            print("  ", kod, "|", r)

    print()
    print("###### G) 698 iptal simülasyonu (mevcut duruma göre) ######")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00698")
    for it in d.items:
        for e in frappe.db.sql(
                "SELECT batch_no, qty, warehouse FROM `tabSerial and Batch Entry` WHERE parent=%s ORDER BY idx",
                it.serial_and_batch_bundle, as_dict=True):
            cur = frappe.db.get_value("Batch", e["batch_no"], "batch_qty") or 0
            sonra = cur - e["qty"]
            print(f"   {e['batch_no']} | katki {e['qty']} | simdi {cur} | sonra {sonra} | {'NEGATIF' if sonra < -0.0001 else 'OK'}")

    print()
    print("###### H) 750 iptal simülasyonu (mevcut duruma göre) ######")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00750")
    for it in d.items:
        for e in frappe.db.sql(
                "SELECT batch_no, qty, warehouse FROM `tabSerial and Batch Entry` WHERE parent=%s ORDER BY idx",
                it.serial_and_batch_bundle, as_dict=True):
            cur = frappe.db.get_value("Batch", e["batch_no"], "batch_qty") or 0
            sonra = cur - e["qty"]
            print(f"   {e['batch_no']} | katki {e['qty']} | simdi {cur} | sonra {sonra} | {'NEGATIF' if sonra < -0.0001 else 'OK'}")

    print("DONE|", frappe.utils.now())