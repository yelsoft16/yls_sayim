import frappe
import re


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== A) RECO İÇERİK ==")
    for nm in ["MAT-RECO-2026-00122", "MAT-RECO-2026-00078", "MAT-RECO-2026-00006"]:
        hd = frappe.db.sql(
            """SELECT name, docstatus, posting_date, owner, creation, purpose
               FROM `tabStock Reconciliation` WHERE name=%s""", nm, as_dict=True)
        print("--", nm, "|", hd)
        items = frappe.db.sql(
            """SELECT c.item_code, c.qty, c.warehouse, c.batch_no, c.current_qty
               FROM `tabStock Reconciliation Item` c JOIN `tabStock Reconciliation` p ON p.name=c.parent
               WHERE p.name=%s""", nm, as_dict=True)
        for r in items:
            print("   R|", r["item_code"], "|qty=", r["qty"], "|", r["warehouse"], "|b=", r["batch_no"],
                  "|cur=", r["current_qty"])

    print()
    print("== B) 09-28 17:16 HATASI — ARGUMANLAR ==")
    rows = frappe.db.sql(
        "SELECT error FROM `tabError Log` WHERE creation='2026-09-28 17:16:08.625415'", as_dict=True)
    if rows:
        e = rows[0]["error"]
        items = re.findall(r'"item_code":\s*"([^"]+)"', e)[:30]
        bno = re.findall(r'"batch_no":\s*"([^"]+)"', e)[:30]
        qtys = re.findall(r'"qty":\s*([0-9.]+)', e)[:40]
        wh = re.findall(r'"warehouse":\s*"([^"]+)"', e)[:30]
        dn_ = re.findall(r'"(new-stock-reconciliation[^"]*)"', e)[:5]
        print("  ITEMS|", items)
        print("  BATCH|", bno)
        print("  QTYS|", qtys)
        print("  WH|", wh)
        print("  DOC|", dn_)

    print()
    print("== C) SON 5 GÜNDE 'değişikliği yok' HATALARI ==")
    for r in frappe.db.sql(
            """SELECT creation, LEFT(REPLACE(error,'\\n',' | '),300) e FROM `tabError Log`
               WHERE creation >= '2026-09-24' AND error LIKE '%%değişikliği yok%%' ORDER BY creation DESC""",
            as_dict=True):
        print("  E|", r["creation"])

    print()
    print("== D) SON 10 GÜN RECO VERSIONS ==")
    for r in frappe.db.sql(
            """SELECT name, creation, owner, docname FROM `tabVersion`
               WHERE ref_doctype='Stock Reconciliation' AND creation >= '2026-09-20'
               ORDER BY creation DESC LIMIT 20""", as_dict=True):
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        print("  V|", r["creation"], "|", r["docname"], "|", r["owner"], "|", data[:250].replace("\n", " "))

    print()
    print("== E) BATCH DNSP225 KALAN HAREKETLER (son 30) ==")
    toplam = 0.0
    for r in frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.voucher_type, sabb.docstatus, sbe.qty, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no='MMŞ 0008-DNSP225' AND sabb.docstatus=1
               ORDER BY sabb.creation DESC LIMIT 30""", as_dict=True):
        toplam += r["qty"]
        print("  B|", r["creation"], "|", r["voucher_no"], "|ds=", r["docstatus"], "|qty=", r["qty"])
    print("SON30_NET|", toplam)

    print()
    print("== F) 6226 GEÇEN HERHANGİ BİR KAYIT ==")
    for t, kol in [("tabVersion", "data"), ("tabComment", "content"), ("tabError Log", "error")]:
        rr = frappe.db.sql(
            f"""SELECT COUNT(*) c FROM `{t}` WHERE {kol} LIKE '%%6226%%'""")[0][0]
        print(f"  {t}|", rr)
    rr = frappe.db.sql(
        """SELECT name, creation, docname, data FROM `tabVersion`
           WHERE data LIKE '%%6226%%' ORDER BY creation DESC LIMIT 10""", as_dict=True)
    for r in rr:
        print("  V6226|", r["creation"], "|", r["docname"], "|", r["data"][:400])

    print()
    print("== G) BİN'DEKİ OTHER ALANLAR (MMŞ 0008) ==")
    for r in frappe.db.sql(
            """SELECT name, warehouse, actual_qty, ordered_qty, indented_qty, planned_qty,
                      reserved_qty, reserved_qty_for_production, reserved_qty_for_sub_contract,
                      reserved_qty_for_production_plan, projected_qty, stock_value
               FROM `tabBin` WHERE item_code=%s""", kod, as_dict=True):
        print("  BIN|", r)