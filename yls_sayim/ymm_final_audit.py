import frappe

ITEMS = ["YMM 0012", "YMM 0020", "YMM 0018"]
KEY_BATCHES = {"2026/8": 0.0, "YMM 0012-2026/7": 6.0, "YMM 0012-2026/9": 1.0,
               "YMM 0020-2026/7": 43.0, "YMM 0020-2026/8": 0.0, "YMM 0020-2026/9": 43.0}


def execute():
    print("NOW|", frappe.utils.now())
    ok = True

    # 1) Parti <-> Bin mutabakati + negatif taramasi
    for kod in ITEMS:
        rows = frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s ORDER BY name", kod, as_dict=True)
        tot, negs = 0.0, []
        for r in rows:
            q = float(r["batch_qty"] or 0)
            tot += q
            if q < -1e-6:
                negs.append((r["name"], q))
        bins = frappe.db.sql(
            "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty!=0", kod, as_dict=True)
        bsum = sum(float(b["actual_qty"]) for b in bins)
        recon = "OK" if abs(tot - bsum) < 0.01 else "FARKLI"
        if negs or recon != "OK":
            ok = False
        print(f"RECON| {kod} | batch_toplam={round(tot,3)} | Bin_toplam={round(bsum,3)} | {recon} | negatif: {negs or '-'}")
        for b in bins:
            print("   BIN|", b["warehouse"], "|", b["actual_qty"])

    # 2) Kritik partiler: batch_qty = SBE toplami = beklenen
    for b, exp in KEY_BATCHES.items():
        s = float(frappe.db.sql(
            """SELECT COALESCE(SUM(sbe.qty),0) FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.batch_no=%s AND sabb.docstatus=1 AND sabb.is_cancelled=0 AND sbe.is_cancelled=0""",
            b)[0][0])
        q = float(frappe.db.get_value("Batch", b, "batch_qty") or 0)
        good = abs(s - exp) < 1e-6 and abs(q - exp) < 1e-6
        if not good:
            ok = False
        print(f"KEY| {b} | batch_qty={q} | sbe={s} | beklenen={exp} | {'OK' if good else 'HATA'}")

    # 3) 698 son durum
    ds = frappe.db.get_value("Stock Entry", "MAT-STE-2026-00698", "docstatus")
    sle = frappe.db.sql(
        "SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-STE-2026-00698' AND is_cancelled=0")[0][0]
    gl = frappe.db.sql(
        "SELECT COUNT(*) FROM `tabGL Entry` WHERE voucher_no='MAT-STE-2026-00698' AND is_cancelled=0")[0][0]
    print(f"SE698| ds={ds} | aktifSLE={sle} | aktifGL={gl}")
    if ds != 2 or sle or gl:
        ok = False
    for sabb in ("SABB-00005995", "SABB-00005996"):
        d = frappe.db.get_value("Serial and Batch Bundle", sabb, ["docstatus", "is_cancelled"], as_dict=True)
        c = frappe.db.sql(
            "SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE parent=%s AND is_cancelled=0", sabb)[0][0]
        print(f"   SABB698| {sabb} | ds={d['docstatus']} | canc={d['is_cancelled']} | aktifSBE={c}")
        if d["docstatus"] != 2 or not d["is_cancelled"] or c:
            ok = False

    # 4) Duzenlenen bundle'lar
    for sabb, exp_tot in (("SABB-00006182", -10.0), ("SABB-00006203", -31.5)):
        rows2 = frappe.db.sql(
            "SELECT batch_no, qty FROM `tabSerial and Batch Entry` WHERE parent=%s AND is_cancelled=0 ORDER BY idx",
            sabb, as_dict=True)
        tot2 = sum(float(r["qty"]) for r in rows2)
        hdr = frappe.db.get_value("Serial and Batch Bundle", sabb, ["total_qty", "docstatus"], as_dict=True)
        good = abs(tot2 - exp_tot) < 1e-6 and float(hdr["total_qty"]) == exp_tot and hdr["docstatus"] == 1
        if not good:
            ok = False
        print(f"BUNDLE| {sabb} | {[(r['batch_no'], float(r['qty'])) for r in rows2]} | toplam={tot2} | hdr={hdr['total_qty']} | {'OK' if good else 'HATA'}")

    # 5) 750 saglam mi
    d750 = frappe.db.get_value("Stock Entry", "MAT-STE-2026-00750",
                               ["docstatus", "total_incoming_value", "total_outgoing_value"], as_dict=True)
    print("SE750|", d750)
    for r in frappe.db.sql(
            """SELECT name, docstatus, is_cancelled, total_qty FROM `tabSerial and Batch Bundle`
               WHERE voucher_no='MAT-STE-2026-00750' ORDER BY name""", as_dict=True):
        print("   B750|", r)

    # 6) Taslak SE taramasi (son gun)
    drafts = frappe.db.sql(
        """SELECT DISTINCT p.name, p.stock_entry_type, p.owner, p.creation
           FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
           WHERE c.item_code IN ('YMM 0012','YMM 0020','YMM 0018') AND p.docstatus=0 AND p.creation >= '2026-10-01'
           ORDER BY p.creation DESC""", as_dict=True)
    print("DRAFTS|", drafts or "(yok)")

    # 7) Repost kuyrugu
    q = frappe.db.sql(
        "SELECT name, item_code, status FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')",
        as_dict=True)
    print("REPOST_KUYRUK|", q or "(bos)")
    if q:
        ok = False

    # 8) Son hatalar (17:08 sonrasi)
    errs = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error,'\n',' | '),130) e FROM `tabError Log`
           WHERE creation >= '2026-10-03 17:08:00' ORDER BY creation DESC LIMIT 10""", as_dict=True)
    print("YENI_HATA|", len(errs))
    for e in errs:
        print("   ", e["creation"], "|", e["e"])

    print("AUDIT_OK|", ok)