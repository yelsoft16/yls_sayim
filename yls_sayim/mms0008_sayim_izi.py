import frappe
import re


def execute():
    print("NOW|", frappe.utils.now())
    kod = "MMŞ 0008"

    print("== 1) ERROR LOG: 'MMŞ 0008' GEÇEN TÜM KAYITLAR (tam) ==")
    rows = frappe.db.sql(
        """SELECT name, creation, method FROM `tabError Log`
           WHERE error LIKE '%%MMŞ 0008%%' ORDER BY creation DESC LIMIT 40""", as_dict=True)
    print("SAYI|", len(rows))
    for r in rows:
        err = frappe.db.get_value("Error Log", r["name"], "error") or ""
        print("== E|", r["creation"], "|", (r["method"] or "")[:80])
        # ilk 2 satır detay
        print("   ", err[:500].replace("\n", " | ")[:500])

    print()
    print("== 2) ERROR LOG: 6226 VEYA 439 GEÇEN ==")
    rows = frappe.db.sql(
        """SELECT name, creation, method FROM `tabError Log`
           WHERE error LIKE '%%6226%%' OR error LIKE '%% 439 %%' OR error LIKE '%%439 %%'
           ORDER BY creation DESC LIMIT 30""", as_dict=True)
    for r in rows:
        err = frappe.db.get_value("Error Log", r["name"], "error") or ""
        print("== E|", r["creation"], "|", (r["method"] or "")[:80])
        print("   ", err[:400].replace("\n", " | ")[:400])

    print()
    print("== 3) BUGÜN/DÜN DEPO KULLANICISININ İŞLEMLERİ ==")
    for user in ["depo@furisan.com", "ayse@furisan.com", "esra@furisan.com"]:
        rows = frappe.db.sql(
            """SELECT 'Comment' t, creation, reference_doctype, reference_name FROM `tabComment`
               WHERE owner=%s AND creation >= '2026-09-29'
               UNION ALL
               SELECT 'Version', creation, ref_doctype, docname FROM `tabVersion`
               WHERE owner=%s AND creation >= '2026-09-29'
               ORDER BY creation DESC LIMIT 40""", (user, user), as_dict=True)
        if rows:
            print(f"-- {user}: {len(rows)}")
            for r in rows[:25]:
                print("   ", r["creation"], "|", r["t"], "|", r["reference_doctype"], "|", r["reference_name"])

    print()
    print("== 4) STOCK RECONCILIATION TASLAKLARI (tüm user) ==")
    rows = frappe.db.sql(
        """SELECT name, owner, creation, modified FROM `tabStock Reconciliation`
           WHERE docstatus=0 ORDER BY creation DESC LIMIT 20""", as_dict=True)
    for r in rows:
        items = frappe.db.sql(
            "SELECT item_code, qty FROM `tabStock Reconciliation Item` WHERE parent=%s LIMIT 5",
            r["name"], as_dict=True)
        print("  DRAFT|", r["name"], "|", r["owner"], "|", r["creation"], "|", items)