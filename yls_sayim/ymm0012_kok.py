import frappe
import re


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) DUPLICATE ENTRY HATALARI (10 gun)")
    rows = frappe.db.sql(
        """SELECT creation, owner, LEFT(REPLACE(error, '\\n', ' | '), 300) e
           FROM `tabError Log` WHERE creation >= DATE_SUB(NOW(), INTERVAL 10 DAY)
             AND error LIKE '%%Duplicate entry%%' ORDER BY creation DESC LIMIT 50""", as_dict=True)
    print("SAYI|", len(rows))
    for r in rows:
        m = re.search(r"Duplicate entry '([^']+)'", r["e"])
        print("D|", r["creation"], "|", r["owner"], "|", (m.group(1) if m else "?"))

    print("== 2) '2026/9' REF KONTROL (silinebilir mi)")
    for t in ["Serial and Batch Entry", "Stock Ledger Entry"]:
        try:
            n = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{t}` WHERE batch_no='2026/9'")[0][0]
            print("  REF|", t, "=", n)
        except Exception as e:
            print("  REF_HATA|", t, repr(e)[:90])
    for t in ["Delivery Note Item", "Sales Invoice Item", "Stock Entry Detail", "Purchase Receipt Item",
              "Purchase Invoice Item", "Stock Reconciliation Item"]:
        try:
            n = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{t}` WHERE batch_no='2026/9'")[0][0]
            print("  REF|", t, "=", n)
        except Exception as e:
            print("  REF_HATA|", t, repr(e)[:90])
    n = frappe.db.sql(
        """SELECT COUNT(*) c FROM `tabSerial and Batch Bundle` WHERE name IN
           (SELECT parent FROM `tabSerial and Batch Entry` WHERE batch_no='2026/9')""")[0][0]
    print("  REF| SABB-parent =", n)

    print("== 3) YMM 0012 / 0015 / 0020 BATCHLERI (simdi)")
    for item in ["YMM 0012", "YMM 0015", "YMM 0020"]:
        print("--", item)
        for b in frappe.db.sql(
                """SELECT name, batch_qty, disabled, creation FROM `tabBatch` WHERE item=%s ORDER BY creation""",
                item, as_dict=True):
            sab = frappe.db.sql(
                "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE batch_no=%s", b["name"])[0][0]
            print("  B|", b["name"], "|qty=", b["batch_qty"], "|sabb_kullanim=", sab, "|cr=", b["creation"])

    print("== 4) KISA ISIM GLOBAL")
    print("  ", frappe.db.sql(
        """SELECT name, item, batch_qty FROM `tabBatch`
           WHERE name IN ('2025/1','2026/7','2026/8','2026/9','2026/10')""", as_dict=True))

    print("== 5) SON HAREKETLER (12:26 sonrasi)")
    rows = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error, '\\n', ' | '), 220) e FROM `tabError Log`
           WHERE creation >= '2026-09-28 12:26:30' ORDER BY creation DESC LIMIT 15""", as_dict=True)
    print("SON_HATA|", len(rows))
    for r in rows:
        print("  L|", r["creation"], "|", r["e"][:190])
    rows = frappe.db.sql(
        """SELECT name, item, batch_qty, creation FROM `tabBatch`
           WHERE creation >= '2026-09-28 12:26:30' ORDER BY creation DESC LIMIT 20""", as_dict=True)
    print("SON_BATCH|", len(rows))
    for r in rows:
        print("  NB|", r["creation"], "|", r["item"], "|", r["name"], "|", r["batch_qty"])
    rows = frappe.db.sql(
        """SELECT name, docstatus, stock_entry_type, modified FROM `tabStock Entry`
           WHERE modified >= '2026-09-28 12:26:30' ORDER BY modified DESC LIMIT 10""", as_dict=True)
    print("SON_STE|", rows)

    print("== 6) 'does not exist' PARTI HATALARI (3 gun)")
    rows = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error, '\\n', ' | '), 260) e FROM `tabError Log`
           WHERE creation >= DATE_SUB(NOW(), INTERVAL 3 DAY)
             AND (error LIKE '%%does not exists%%' OR error LIKE '%%mevcut değil%%')
           ORDER BY creation DESC LIMIT 15""", as_dict=True)
    print("SAYI|", len(rows))
    for r in rows:
        print("  N|", r["creation"], "|", r["e"][:210])