import frappe
import json

# Hedef partiler
BATCHES = ["2026/8", "YMM 0012-2026/7", "YMM 0012-2026/9",
           "YMM 0020-2026/7", "YMM 0020-2026/8", "YMM 0020-2026/9"]
SABB_739 = "SABB-00006182"   # MAT-STE-2026-00739 YMM 0012 bundle
SABB_747 = "SABB-00006203"   # MAT-STE-2026-00747 YMM 0020 bundle


def sbe_sum(b):
    return frappe.db.sql(
        """SELECT COALESCE(SUM(sbe.qty),0) FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.batch_no=%s AND sabb.docstatus=1""", b)[0][0]


def sbe_rows(b):
    return frappe.db.sql(
        """SELECT sabb.name sabb, sabb.docstatus ds, sabb.type_of_transaction tt, sabb.creation cr,
                  sabb.voucher_no vn, sbe.name sbe, sbe.idx ix, sbe.qty q, sbe.warehouse w
           FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.batch_no=%s ORDER BY sabb.creation, sbe.idx""", b, as_dict=True)


def dump_row(sbe_name):
    return frappe.db.sql("SELECT * FROM `tabSerial and Batch Entry` WHERE name=%s", sbe_name, as_dict=True)


def execute():
    print("NOW|", frappe.utils.now())

    print("== A) SBE SCHEMA ==")
    cols = [r for r in frappe.db.sql("SHOW COLUMNS FROM `tabSerial and Batch Entry`", as_dict=True)]
    print("COLS|", [(r["Field"], r["Type"]) for r in cols])
    print("SAMPLE|", dump_row(frappe.db.sql("SELECT name FROM `tabSerial and Batch Entry` LIMIT 1")[0][0]))
    print("NAME_PAT|", frappe.db.sql("SELECT name FROM `tabSerial and Batch Entry` ORDER BY creation DESC LIMIT 5", pluck=True))

    print()
    print("== B) SABB 739/747 satirlari ==")
    for s in (SABB_739, SABB_747):
        print(" --", s)
        for r in frappe.db.sql(
                "SELECT sbe.* FROM `tabSerial and Batch Entry` sbe WHERE sbe.parent=%s ORDER BY sbe.idx",
                s, as_dict=True):
            print("   ", {k: v for k, v in r.items() if k not in ("parentfield", "parenttype", "docstatus")})

    print()
    print("== C) Parti kullanimlari (TAM) ==")
    for b in BATCHES:
        print(" --", b, "| batch_qty:", frappe.db.get_value("Batch", b, "batch_qty"), "| SBE_toplam:", sbe_sum(b))
        for r in sbe_rows(b):
            print("    ", r["cr"], "|", r["vn"], "| ds:", r["ds"], "|", r["tt"], "| q:", r["q"], "| sbe:", r["sbe"])

    print()
    print("== D) Stock Settings ==")
    ss = frappe.get_single("Stock Settings")
    print("  allow_negative_stock:", ss.allow_negative_stock,
          "| use_serial_batch_fields:", ss.get("use_serial_batch_fields"))

    print()
    print("== E) Bu urunler icin Stock Reconciliation var mi ==")
    for kod in ("YMM 0012", "YMM 0020", "YMM 0018"):
        for r in frappe.db.sql(
                """SELECT DISTINCT p.name, p.docstatus, p.posting_date FROM `tabStock Reconciliation Item` c
                   JOIN `tabStock Reconciliation` p ON p.name=c.parent WHERE c.item_code=%s""", kod, as_dict=True):
            print("  ", kod, "|", r)

    print()
    print("== F) 698 / 739 / 747 bundle durumlari ==")
    for vn in ("MAT-STE-2026-00698", "MAT-STE-2026-00739", "MAT-STE-2026-00747", "MAT-STE-2026-00750"):
        print(" --", vn)
        for r in frappe.db.sql(
                """SELECT sabb.name, sabb.docstatus, sabb.item_code, sabb.type_of_transaction,
                          sabb.total_qty, sabb.is_cancelled
                   FROM `tabSerial and Batch Bundle` sabb
                   WHERE sabb.voucher_type='Stock Entry' AND sabb.voucher_no=%s ORDER BY sabb.name""",
                vn, as_dict=True):
            print("   ", r)

    print()
    print("== G) Son hatalar (16:16 dahil) ==")
    for r in frappe.db.sql(
            """SELECT creation, LEFT(REPLACE(error,'\n',' | '),200) e FROM `tabError Log`
               WHERE creation >= '2026-10-03 16:15:00' ORDER BY creation DESC LIMIT 5""", as_dict=True):
        print("  ", r["creation"], "|", r["e"][:190])

    # ---------------- PROBE A: M1 + 698 iptal ----------------
    print()
    print("== PROBE A: M1 realloc + 698 cancel (rollback edilecek) ==")
    try:
        pre = {b: frappe.db.get_value("Batch", b, "batch_qty") for b in BATCHES}
        print("PRE|", pre)

        # M1: 739 -> 2026/8 -3.5 -> -2.0 ; yeni satir /7 -1.5
        frappe.db.sql("UPDATE `tabSerial and Batch Entry` SET qty=-2.0 WHERE parent=%s AND batch_no='2026/8'", SABB_739)
        orig = dump_row(frappe.db.sql(
            "SELECT name FROM `tabSerial and Batch Entry` WHERE parent=%s AND batch_no='2026/8'", SABB_739)[0][0])[0]
        new = dict(orig)
        new["name"] = "PROBE-SBE-739-1"
        new["batch_no"] = "YMM 0012-2026/7"
        new["qty"] = -1.5
        new["idx"] = int(orig.get("idx") or 0) + 1
        colq = ", ".join(f"`{k}`" for k in new)
        valq = ", ".join(["%s"] * len(new))
        frappe.db.sql(f"INSERT INTO `tabSerial and Batch Entry` ({colq}) VALUES ({valq})", list(new.values()))

        # M1: 747 -> /8 -31.5 -> -31.0 ; yeni satir /7 -0.5
        frappe.db.sql("UPDATE `tabSerial and Batch Entry` SET qty=-31.0 WHERE parent=%s AND batch_no='YMM 0020-2026/8'", SABB_747)
        orig2 = dump_row(frappe.db.sql(
            "SELECT name FROM `tabSerial and Batch Entry` WHERE parent=%s AND batch_no='YMM 0020-2026/8'", SABB_747)[0][0])[0]
        new2 = dict(orig2)
        new2["name"] = "PROBE-SBE-747-1"
        new2["batch_no"] = "YMM 0020-2026/7"
        new2["qty"] = -0.5
        new2["idx"] = int(orig2.get("idx") or 0) + 1
        colq2 = ", ".join(f"`{k}`" for k in new2)
        valq2 = ", ".join(["%s"] * len(new2))
        frappe.db.sql(f"INSERT INTO `tabSerial and Batch Entry` ({colq2}) VALUES ({valq2})", list(new2.values()))

        # batch_qty recompute (4 parti)
        for b in ["2026/8", "YMM 0012-2026/7", "YMM 0020-2026/8", "YMM 0020-2026/7"]:
            s = sbe_sum(b)
            frappe.db.set_value("Batch", b, "batch_qty", s, update_modified=False)
            print("AFTERM1|", b, "| batch_qty ->", s)

        # cache temizle
        for dt, dn in [("Serial and Batch Bundle", SABB_739), ("Serial and Batch Bundle", SABB_747),
                       ("Serial and Batch Bundle", "SABB-00005995"), ("Serial and Batch Bundle", "SABB-00005996")]:
            try:
                frappe.clear_document_cache(dt, dn)
            except Exception:
                pass

        # 698 iptal
        d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00698")
        d.flags.ignore_permissions = True
        try:
            d.cancel()
            print("CANCEL_698| OK | ds:", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00698", "docstatus"))
        except Exception as e:
            print("CANCEL_698_ERR|", repr(e)[:500])

        print("POST-698-CANCEL partiler:")
        for b in BATCHES:
            s = sbe_sum(b)
            bq = frappe.db.get_value("Batch", b, "batch_qty")
            print(f"   {b} | batch_qty: {bq} | SBE_toplam: {s} | {'!!NEGATIF!!' if s < -0.0001 else ''}")
        print("BIN:", {kod: frappe.db.sql(
            "SELECT actual_qty FROM `tabBin` WHERE item_code=%s AND warehouse='Yarı Mamül - FURISAN'", kod)[0][0]
            for kod in ("YMM 0012", "YMM 0020")})
    except Exception as e:
        print("PROBE_A_ERR|", repr(e)[:600])
    finally:
        frappe.db.rollback()
        try:
            frappe.clear_cache()
        except Exception:
            pass
        print("PROBE_A_ROLLBACK| 698 ds:", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00698", "docstatus"),
              "| 2026/8:", frappe.db.get_value("Batch", "2026/8", "batch_qty"))

    # ---------------- PROBE B: dogrudan 698 iptal (M1 olmadan) ----------------
    print()
    print("== PROBE B: M1 olmadan sadece 698 cancel (rollback edilecek) ==")
    try:
        d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00698")
        d.flags.ignore_permissions = True
        try:
            d.cancel()
            print("B_CANCEL| OK")
        except Exception as e:
            print("B_CANCEL_ERR|", repr(e)[:400])
        for b in BATCHES:
            s = sbe_sum(b)
            print(f"   {b} | SBE_toplam: {s} | {'!!NEGATIF!!' if s < -0.0001 else ''}")
    except Exception as e:
        print("PROBE_B_ERR|", repr(e)[:400])
    finally:
        frappe.db.rollback()
        print("PROBE_B_ROLLBACK| 698 ds:", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00698", "docstatus"))

    print("DONE|", frappe.utils.now())