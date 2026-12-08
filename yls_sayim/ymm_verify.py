import frappe

BATCHES = {"2026/8": 0.0, "YMM 0012-2026/7": 6.0, "YMM 0012-2026/9": 1.0,
           "YMM 0020-2026/7": 43.0, "YMM 0020-2026/8": 0.0, "YMM 0020-2026/9": 43.0}


def sbe_sum(b):
    return float(frappe.db.sql(
        """SELECT COALESCE(SUM(sbe.qty),0) FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.batch_no=%s AND sabb.docstatus=1""", b)[0][0])


def execute():
    print("NOW|", frappe.utils.now())
    ok = True

    print("== 1) 698 durumu ==")
    ds = frappe.db.get_value("Stock Entry", "MAT-STE-2026-00698", "docstatus")
    n_sle = frappe.db.sql("SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-STE-2026-00698' AND is_cancelled=0")[0][0]
    n_gl = frappe.db.sql("SELECT COUNT(*) FROM `tabGL Entry` WHERE voucher_no='MAT-STE-2026-00698' AND is_cancelled=0")[0][0]
    print(f"  docstatus={ds} (beklenen 2) | aktif SLE={n_sle} | aktif GL={n_gl}")
    ok &= (ds == 2 and n_sle == 0 and n_gl == 0)
    for r in frappe.db.sql(
            """SELECT name, docstatus, is_cancelled, total_qty FROM `tabSerial and Batch Bundle`
               WHERE voucher_type='Stock Entry' AND voucher_no='MAT-STE-2026-00698'""", as_dict=True):
        print("  SABB|", r)

    print("== 2) Parti bakiyeleri ==")
    for b, e in BATCHES.items():
        s = sbe_sum(b)
        q = float(frappe.db.get_value("Batch", b, "batch_qty") or 0)
        flag = "OK" if abs(s - e) < 1e-6 and abs(q - e) < 1e-6 else "FARKLI!"
        ok &= (flag == "OK")
        print(f"  {b} | sbe={s} | batch_qty={q} | beklenen={e} | {flag}")

    print("== 3) Bin (Yarı Mamül) ==")
    for kod, bek in (("YMM 0012", 7.0), ("YMM 0020", 86.0)):
        q = float(frappe.db.sql(
            "SELECT actual_qty FROM `tabBin` WHERE item_code=%s AND warehouse='Yarı Mamül - FURISAN'", kod)[0][0])
        flag = "OK" if abs(q - bek) < 1e-6 else "FARKLI!"
        ok &= (flag == "OK")
        print(f"  {kod} | actual_qty={q} | beklenen={bek} | {flag}")

    print("== 4) 739 / 747 / 700 satir dokumu ==")
    for vn in ("MAT-STE-2026-00739", "MAT-STE-2026-00747", "MAT-STE-2026-00700"):
        d = frappe.get_doc("Stock Entry", vn)
        print(f" -- {vn} | ds={d.docstatus} | {d.stock_entry_type} | WO={d.work_order}")
        for r in frappe.db.sql(
                """SELECT sabb.name sabb, sbe.batch_no b, sbe.qty q, sbe.modified_by mb, sbe.creation cr
                   FROM `tabSerial and Batch Bundle` sabb
                   JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
                   WHERE sabb.voucher_type='Stock Entry' AND sabb.voucher_no=%s AND sabb.docstatus=1
                     AND sabb.item_code IN ('YMM 0012','YMM 0020')
                   ORDER BY sabb.name, sbe.idx""", vn, as_dict=True):
            print("   ", r["sabb"], "|", r["b"], "|", r["q"], "| mb:", r["mb"], "| cr:", r["cr"])

    print("== 5) Acik (tamamlanmamis) WO'lar - bu urunleri tuketen ==")
    rows = frappe.db.sql(
        """SELECT wo.name, wo.production_item, wo.status, wo.docstatus, ri.item_code, ri.required_qty, ri.consumed_qty
           FROM `tabWork Order Item` ri JOIN `tabWork Order` wo ON wo.name=ri.parent
           WHERE ri.item_code IN ('YMM 0012','YMM 0020')
           ORDER BY wo.creation DESC LIMIT 30""", as_dict=True)
    for r in rows:
        print("  ", r)
    if not rows:
        print("   (kayit yok)")

    print("== 6) Bugun 17:00 sonrasi bu urunlerde baska hareket ==")
    for r in frappe.db.sql(
            """SELECT se.name, se.docstatus, se.stock_entry_type, se.owner, se.creation
               FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
               WHERE sed.item_code IN ('YMM 0012','YMM 0020') AND se.creation > '2026-10-03 17:05:00'
               ORDER BY se.creation""", as_dict=True):
        print("  ", r)
    print("   (bos ise temiz)")

    print("== 7) 750 taslak SABB kalintisi ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, is_cancelled, total_qty FROM `tabSerial and Batch Bundle`
               WHERE voucher_type='Stock Entry' AND voucher_no='MAT-STE-2026-00750' ORDER BY creation""", as_dict=True):
        print("  ", r)

    print("== 8) 698 SLE ozet (iptal izi) ==")
    for r in frappe.db.sql(
            """SELECT is_cancelled, COUNT(*) c, COALESCE(SUM(actual_qty),0) q FROM `tabStock Ledger Entry`
               WHERE voucher_no='MAT-STE-2026-00698' GROUP BY is_cancelled""", as_dict=True):
        print("  ", r)

    print("SONUC|", "TAMAM" if ok else "KONTROL GEREK")
    print("DONE|", frappe.utils.now())