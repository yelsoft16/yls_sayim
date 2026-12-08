import frappe

BATCHES = {
    "2026/8": ("YMM 0012", 0.0),
    "YMM 0012-2026/7": ("YMM 0012", 6.0),
    "YMM 0012-2026/9": ("YMM 0012", 1.0),
    "YMM 0020-2026/7": ("YMM 0020", 43.0),
    "YMM 0020-2026/8": ("YMM 0020", 0.0),
    "YMM 0020-2026/9": ("YMM 0020", 43.0),
}
EXTRA = {"YMM 0018-2026/7": None, "YMM 0018-2026/8": None, "YMM 0018-2026/9": None}


def sbe_sum(b):
    return float(frappe.db.sql(
        """SELECT COALESCE(SUM(sbe.qty),0) FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.batch_no=%s AND sbe.is_cancelled=0 AND sabb.is_cancelled=0 AND sabb.docstatus=1""",
        b)[0][0])


def execute():
    print("NOW|", frappe.utils.now())
    print("698| ds:", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00698", "docstatus"),
          "| aktif SLE:", frappe.db.sql(
              "SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-STE-2026-00698' AND is_cancelled=0")[0][0],
          "| aktif GL:", frappe.db.sql(
              "SELECT COUNT(*) FROM `tabGL Entry` WHERE voucher_no='MAT-STE-2026-00698' AND is_cancelled=0")[0][0])

    ok = True
    for b, (item, exp) in BATCHES.items():
        s = sbe_sum(b)
        q = float(frappe.db.get_value("Batch", b, "batch_qty") or 0)
        good = abs(s - exp) < 1e-6 and abs(q - exp) < 1e-6 and s > -1e-6
        ok = ok and good
        print(f"BATCH| {b} | {item} | sbe={s} | batch_qty={q} | beklenen={exp} | {'OK' if good else 'HATA'}")

    print("-- ek partiler (YMM 0018, negatif olmamali) --")
    for b in EXTRA:
        s = sbe_sum(b)
        q = float(frappe.db.get_value("Batch", b, "batch_qty") or 0)
        if s < -1e-6:
            ok = False
        print(f"BATCH| {b} | sbe={s} | batch_qty={q} | {'OK' if s > -1e-6 else 'NEGATIF!'}")

    for kod in ("YMM 0012", "YMM 0020"):
        bin_ = frappe.db.sql(
            "SELECT actual_qty, valuation_rate FROM `tabBin` WHERE item_code=%s AND warehouse='Yarı Mamül - FURISAN'",
            kod, as_dict=True)
        rows = frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, qty_after_transaction FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND warehouse='Yarı Mamül - FURISAN' AND is_cancelled=0
               ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 6""", kod, as_dict=True)
        mn = frappe.db.sql(
            """SELECT MIN(qty_after_transaction) FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND warehouse='Yarı Mamül - FURISAN' AND is_cancelled=0
                 AND posting_date >= '2026-09-01'""", kod)[0][0]
        print(f"ITEM| {kod} | Bin: {bin_}")
        for r in rows:
            print("   SLE|", r["posting_date"], r["voucher_no"], r["actual_qty"], "->", r["qty_after_transaction"])
        print(f"   MIN qat (eylul+): {mn} | {'OK' if (mn is None or float(mn) >= -1e-6) else 'NEGATIF!'}")
        if mn is not None and float(mn) < -1e-6:
            ok = False

    for sabb in ("SABB-00006182", "SABB-00006203"):
        rows = frappe.db.sql(
            "SELECT batch_no, qty FROM `tabSerial and Batch Entry` WHERE parent=%s AND is_cancelled=0 ORDER BY idx",
            sabb, as_dict=True)
        hdr = frappe.db.get_value("Serial and Batch Bundle", sabb, ["total_qty", "docstatus"], as_dict=True)
        tot = sum(float(r["qty"]) for r in rows)
        match = abs(tot - float(hdr["total_qty"]) if hdr and hdr["total_qty"] is not None else 999) < 1e-6
        print(f"SABB| {sabb} | rows: {[(r['batch_no'], float(r['qty'])) for r in rows]} | toplam={tot} | hdr={hdr} | {'OK' if match else 'TUTARSIZ!'}")
        ok = ok and match

    print("-- 750'ye bagli taslak SABB'ler --")
    for r in frappe.db.sql(
            """SELECT name, docstatus, is_cancelled, type_of_transaction FROM `tabSerial and Batch Bundle`
               WHERE voucher_no='MAT-STE-2026-00750' ORDER BY name""", as_dict=True):
        print("  ", r)

    print("-- repost kuyrugu --")
    try:
        rep = frappe.db.sql(
            """SELECT name, item_code, status, voucher_type, voucher_no FROM `tabRepost Item Valuation`
               WHERE status IN ('Queued','In Progress') ORDER BY creation DESC LIMIT 10""", as_dict=True)
        print("REPOST|", rep if rep else "(bos)")
    except Exception as e:
        print("REPOST_ERR|", repr(e)[:120])

    print("-- yeni hatalar (17:05 sonrasi) --")
    errs = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error,'\n',' | '),140) e FROM `tabError Log`
           WHERE creation >= '2026-10-03 17:05:00' ORDER BY creation DESC LIMIT 10""", as_dict=True)
    for r in errs:
        print("  ERR|", r["creation"], "|", r["e"][:130])
    if not errs:
        print("   (temiz)")

    print("VERIFY_OK|", ok)
    print("DONE|", frappe.utils.now())