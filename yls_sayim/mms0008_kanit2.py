import frappe
import re


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== A) RECO-00122 ve RECO-78 İÇERİK ==")
    for nm in ["MAT-RECO-2026-00122", "MAT-RECO-2026-00078", "MAT-RECO-2026-00006"]:
        items = frappe.db.sql(
            """SELECT c.item_code, c.qty, c.warehouse, c.batch_no, c.current_qty, c.current_batch_no
               FROM `tabStock Reconciliation Item` c JOIN `tabStock Reconciliation` p ON p.name=c.parent
               WHERE p.name=%s""", nm, as_dict=True)
        hd = frappe.db.sql(
            """SELECT name, docstatus, posting_date, owner, creation, modified, purpose
               FROM `tabStock Reconciliation` WHERE name=%s""", nm, as_dict=True)
        print("--", nm, "|", hd)
        for r in items:
            print("   R|", r["item_code"], "|qty=", r["qty"], "|", r["warehouse"], "|b=", r["batch_no"],
                  "|cur=", r["current_qty"], "|curb=", r["current_batch_no"])

    print()
    print("== B) 09-28 17:16 HATASI — TAM ARGUMANLAR ==")
    rows = frappe.db.sql(
        "SELECT error FROM `tabError Log` WHERE creation='2026-09-28 17:16:08.625415'", as_dict=True)
    if rows:
        e = rows[0]["error"]
        # JSON payload'dan item/qty izleri
        items = re.findall(r'"item_code":\s*"([^"]+)"', e)[:30]
        bno = re.findall(r'"batch_no":\s*"([^"]+)"', e)[:30]
        qtys = re.findall(r'"qty":\s*([0-9.]+)', e)[:40]
        docnames = re.findall(r'"name":\s*"new-stock-reconciliation[^"]*"', e)[:5]
        wh = re.findall(r'"warehouse":\s*"([^"]+)"', e)[:30]
        print("  ITEMS|", items)
        print("  BATCH|", bno)
        print("  QTYS|", qtys)
        print("  DOC|", docnames)
        print("  WH|", wh)
        # ilk 3000 char
        print("  RAW|", e[:2500].replace("\n", " | ")[:2500])

    print()
    print("== C) SON 5 GÜNDE 'MİKTAR VEYA DEĞER' HATASI ==")
    for r in frappe.db.sql(
            """SELECT creation, LEFT(REPLACE(error,'\\n',' | '),400) e FROM `tabError Log`
               WHERE creation >= '2026-09-24' AND error LIKE '%%değişikliği yok%%' ORDER BY creation DESC""",
            as_dict=True):
        print("  E|", r["creation"], "|", r["e"][:350])

    print()
    print("== D) VERSION: son 10 gün Stock Reconciliation ==")
    for r in frappe.db.sql(
            """SELECT name, creation, owner, docname FROM `tabVersion`
               WHERE ref_doctype='Stock Reconciliation' AND creation >= '2026-09-20'
               ORDER BY creation DESC LIMIT 20""", as_dict=True):
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        print("  V|", r["creation"], "|", r["docname"], "|", r["owner"], "|", data[:300])

    print()
    print("== E) ERROR LOG'DA 439 VE MMŞ 0008 BİRLİKTE ==")
    for r in frappe.db.sql(
            """SELECT creation, LEFT(REPLACE(error,'\\n',' | '),200) e FROM `tabError Log`
               WHERE creation >= '2026-09-20' AND error LIKE '%%439%%' AND (error LIKE '%%MŞ%%' OR error LIKE '%%MMS%%')
               ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print("  E|", r["creation"], "|", r["e"][:180])