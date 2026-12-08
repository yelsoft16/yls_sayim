import frappe
from frappe.utils import now

# --- Sabitler ---
SE698 = "MAT-STE-2026-00698"
EDITS = [
    # (sabb, mevcut satirin batchi, yeni qty, eklenecek batch, eklenecek qty)
    ("SABB-00006182", "2026/8", -2.0, "YMM 0012-2026/7", -1.5),            # MAT-STE-2026-00739 (WO 370)
    ("SABB-00006203", "YMM 0020-2026/8", -31.0, "YMM 0020-2026/7", -0.5),  # MAT-STE-2026-00747 (WO 371)
]
ONCE = {"2026/8": 5.5, "YMM 0012-2026/7": 14.5, "YMM 0012-2026/9": 7.5,
        "YMM 0020-2026/7": 81.5, "YMM 0020-2026/8": 37.5, "YMM 0020-2026/9": 81.0}
SONRA = {"2026/8": 0.0, "YMM 0012-2026/7": 6.0, "YMM 0012-2026/9": 1.0,
         "YMM 0020-2026/7": 43.0, "YMM 0020-2026/8": 0.0, "YMM 0020-2026/9": 43.0}


def sbe_sum(b):
    return float(frappe.db.sql(
        """SELECT COALESCE(SUM(sbe.qty),0) FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.batch_no=%s AND sabb.docstatus=1""", b)[0][0])


def batch_qty(b):
    return float(frappe.db.get_value("Batch", b, "batch_qty") or 0)


def gen_name():
    while True:
        n = frappe.generate_hash(length=10)
        if not frappe.db.exists("Serial and Batch Entry", n):
            return n


def execute():
    print("NOW|", now())
    try:
        # 0) Mevcut durum dogrulama (beklenenden farkliysa DUR)
        assert frappe.db.get_value("Stock Entry", SE698, "docstatus") == 1, "698 submitli degil!"
        for b, e in ONCE.items():
            s, q = sbe_sum(b), batch_qty(b)
            assert abs(s - e) < 1e-6 and abs(q - e) < 1e-6, f"DURUM FARKLI {b}: sbe={s} bq={q} beklenen={e}"
        sabb698 = frappe.db.sql(
            """SELECT name FROM `tabSerial and Batch Bundle`
               WHERE voucher_type='Stock Entry' AND voucher_no=%s AND docstatus=1""", SE698, pluck=True)
        print("698 SABB|", sabb698)
        assert set(sabb698) == {"SABB-00005995", "SABB-00005996"}, "698 SABB seti farkli!"
        print("BIN_ONCE| YMM 0012:", frappe.db.sql(
            "SELECT actual_qty FROM `tabBin` WHERE item_code='YMM 0012' AND warehouse='Yarı Mamül - FURISAN'")[0][0],
            "| YMM 0020:", frappe.db.sql(
            "SELECT actual_qty FROM `tabBin` WHERE item_code='YMM 0020' AND warehouse='Yarı Mamül - FURISAN'")[0][0])

        # 1) SBE duzenlemeleri
        for sabb, row_batch, new_qty, add_batch, add_qty in EDITS:
            rows = frappe.db.sql(
                """SELECT * FROM `tabSerial and Batch Entry`
                   WHERE parent=%s AND batch_no=%s AND is_cancelled=0""", (sabb, row_batch), as_dict=True)
            assert len(rows) == 1, f"{sabb}/{row_batch}: {len(rows)} satir bulundu!"
            r = rows[0]
            old_qty = float(r["qty"])
            print(f"EDIT| {sabb} | {row_batch} | {old_qty} -> {new_qty}")
            frappe.db.sql(
                """UPDATE `tabSerial and Batch Entry` SET qty=%s, modified=%s, modified_by='Administrator'
                   WHERE name=%s""", (new_qty, now(), r["name"]))
            new = dict(r)
            new["name"] = gen_name()
            new["batch_no"] = add_batch
            new["qty"] = add_qty
            new["idx"] = int(frappe.db.sql(
                "SELECT COALESCE(MAX(idx),0) FROM `tabSerial and Batch Entry` WHERE parent=%s", sabb)[0][0]) + 1
            new["creation"] = now()
            new["modified"] = now()
            new["modified_by"] = "Administrator"
            new["owner"] = "Administrator"
            cols = ", ".join(f"`{k}`" for k in new)
            vals = ", ".join(["%s"] * len(new))
            frappe.db.sql(f"INSERT INTO `tabSerial and Batch Entry` ({cols}) VALUES ({vals})", list(new.values()))
            print(f"ADD | {sabb} | {add_batch} | {add_qty} | yeni satir: {new['name']}")
            frappe.clear_document_cache("Serial and Batch Bundle", sabb)

        # 2) batch_qty senkronu (duzenlenen partiler)
        for b in ["2026/8", "YMM 0012-2026/7", "YMM 0020-2026/8", "YMM 0020-2026/7"]:
            s = sbe_sum(b)
            frappe.db.set_value("Batch", b, "batch_qty", s, update_modified=False)
            print(f"BQ | {b} -> {s}")

        # 3) 698 iptal
        d = frappe.get_doc("Stock Entry", SE698)
        d.flags.ignore_permissions = True
        d.cancel()
        print("CANCEL| 698 ds:", frappe.db.get_value("Stock Entry", SE698, "docstatus"))

        # 3b) 698 izleri
        n_sle = frappe.db.sql(
            "SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE voucher_no=%s AND is_cancelled=0", SE698)[0][0]
        n_gl = frappe.db.sql(
            "SELECT COUNT(*) FROM `tabGL Entry` WHERE voucher_no=%s AND is_cancelled=0", SE698)[0][0]
        sabb_ds = frappe.db.sql(
            """SELECT name, docstatus, is_cancelled FROM `tabSerial and Batch Bundle`
               WHERE voucher_type='Stock Entry' AND voucher_no=%s""", SE698, as_dict=True)
        print("IZ| aktif SLE:", n_sle, "| aktif GL:", n_gl, "| SABB:", sabb_ds)
        assert n_sle == 0, "698 SLE'leri iptal edilmedi!"
        assert frappe.db.get_value("Stock Entry", SE698, "docstatus") == 2

        # 4) Son dogrulama
        print("== SON DURUM ==")
        for b, e in SONRA.items():
            s, q = sbe_sum(b), batch_qty(b)
            if abs(q - s) > 1e-6:
                frappe.db.set_value("Batch", b, "batch_qty", s, update_modified=False)
                q = s
                print(f"  BQ_DUZELT| {b} -> {s}")
            flag = "OK" if abs(s - e) < 1e-6 and s >= -1e-6 else "FARKLI!"
            assert flag == "OK", f"SON DURUM FARKLI {b}: sbe={s} beklenen={e}"
            print(f"  {b} | batch_qty={q} | sbe={s} | beklenen={e} | {flag}")
        print("BIN_SON| YMM 0012:", frappe.db.sql(
            "SELECT actual_qty FROM `tabBin` WHERE item_code='YMM 0012' AND warehouse='Yarı Mamül - FURISAN'")[0][0],
            "| YMM 0020:", frappe.db.sql(
            "SELECT actual_qty FROM `tabBin` WHERE item_code='YMM 0020' AND warehouse='Yarı Mamül - FURISAN'")[0][0])

        frappe.db.commit()
        frappe.clear_cache()
        print("COMMITTED|", now())
    except Exception as e:
        frappe.db.rollback()
        print("ROLLED_BACK|", repr(e)[:500])
        raise


if __name__ == "__main__":
    execute()