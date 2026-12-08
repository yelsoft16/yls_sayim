import frappe

TARGETS = ["SABB-00006241", "SABB-00006242"]


def col_tables():
    return frappe.db.sql(
        """SELECT table_name AS tn, column_name AS col FROM information_schema.columns
           WHERE table_schema = DATABASE() AND table_name LIKE 'tab%%'
             AND column_name IN ('serial_and_batch_bundle','rejected_serial_and_batch_bundle',
                                 'current_serial_and_batch_bundle')""", as_dict=True)


def execute():
    print("NOW|", frappe.utils.now())
    t = tuple(TARGETS)

    print("== 1) Kayitlar ==")
    for name in TARGETS:
        hdr = frappe.db.get_value("Serial and Batch Bundle", name, "*", as_dict=True)
        print("HDR|", name, "| ds:", hdr.get("docstatus"), "| canc:", hdr.get("is_cancelled"),
              "|", hdr.get("type_of_transaction"), "| voucher:", hdr.get("voucher_no"),
              "| detail:", hdr.get("voucher_detail_no"), "| total:", hdr.get("total_qty"),
              "| owner:", hdr.get("owner"), "| cr:", hdr.get("creation"))
        for e in frappe.db.sql(
                "SELECT name, batch_no, qty FROM `tabSerial and Batch Entry` WHERE parent=%s ORDER BY idx",
                name, as_dict=True):
            print("  SBE|", e)

    print("== 2) Referans taramasi (tum Link kolonlari) ==")
    clean = True
    for row in col_tables():
        tn, col = row["tn"], row["col"]
        n = frappe.db.sql(f"SELECT COUNT(*) FROM `{tn}` WHERE `{col}` IN %(t)s", {"t": t})[0][0]
        if n:
            rows = frappe.db.sql(f"SELECT name FROM `{tn}` WHERE `{col}` IN %(t)s LIMIT 5", {"t": t}, pluck=True)
            print("REF|", tn, "|", col, "| adet:", n, "| ornek:", rows)
            clean = False
    n_batch = frappe.db.sql(
        "SELECT COUNT(*) FROM `tabBatch` WHERE reference_name IN %(t)s", {"t": t})[0][0]
    n_sle = frappe.db.sql(
        "SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE serial_and_batch_bundle IN %(t)s", {"t": t})[0][0]
    n_gl = frappe.db.sql(
        """SELECT COUNT(*) FROM `tabGL Entry` WHERE against_voucher_type='Serial and Batch Bundle'
           AND against_voucher IN %(t)s""", {"t": t})[0][0]
    print("REF| Batch.reference_name:", n_batch, "| SLE:", n_sle, "| GL:", n_gl)
    if n_batch or n_sle or n_gl:
        clean = False
    print("TEMIZ|", clean)
    if not clean:
        print("DURDURULDU| referans var, silinmedi")
        return

    print("== 3) Canli baglar saglam mi (750) ==")
    for r in frappe.db.sql(
            """SELECT idx, item_code, serial_and_batch_bundle FROM `tabStock Entry Detail`
               WHERE parent='MAT-STE-2026-00750' ORDER BY idx""", as_dict=True):
        print("  750IT|", r)

    before = {}
    for kod in ("YMM 0012", "YMM 0020", "YMM 0018"):
        before[kod] = frappe.db.sql("SELECT SUM(actual_qty) FROM `tabBin` WHERE item_code=%s", kod)[0][0]

    print("== 4) Silme ==")
    for name in TARGETS:
        try:
            frappe.delete_doc("Serial and Batch Bundle", name, force=True,
                              ignore_on_trash=True, ignore_permissions=True)
            print("DELETED|", name)
        except Exception as e:
            print("DEL_ERR|", name, "|", repr(e)[:300])
    frappe.db.commit()
    frappe.clear_cache()

    print("== 5) Dogrulama ==")
    all_gone = True
    for name in TARGETS:
        ex = frappe.db.exists("Serial and Batch Bundle", name)
        n = frappe.db.sql("SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE parent=%s", name)[0][0]
        if ex or n:
            all_gone = False
        print("CHECK|", name, "| exists:", bool(ex), "| sbe:", n)
    for kod in ("YMM 0012", "YMM 0020", "YMM 0018"):
        after = frappe.db.sql("SELECT SUM(actual_qty) FROM `tabBin` WHERE item_code=%s", kod)[0][0]
        ok = before[kod] == after
        if not ok:
            all_gone = False
        print("BIN|", kod, "| once:", before[kod], "| sonra:", after, "|", "OK" if ok else "DEGISTI!")
    kalan = frappe.db.sql(
        """SELECT name, docstatus FROM `tabSerial and Batch Bundle`
           WHERE voucher_no='MAT-STE-2026-00750' ORDER BY name""", as_dict=True)
    print("750_BUNDLE|", kalan)
    print("TASLAK_KALAN|", [r for r in kalan if r["docstatus"] == 0] or "(yok)")
    print("SONUC|", "OK" if all_gone else "SORUN VAR")
    print("DONE|", frappe.utils.now())