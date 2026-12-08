import frappe
import json


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) DN-00537 TAM İÇERİK + VERSİYONLARI ==")
    print("HDR|", frappe.db.sql(
        """SELECT name, docstatus, posting_date, customer_name, owner, creation, amended_from
           FROM `tabDelivery Note` WHERE name LIKE 'MAT-DN-2026-00537%%'""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT item_code, qty, batch_no FROM `tabDelivery Note Item`
               WHERE parent LIKE 'MAT-DN-2026-00537%%' ORDER BY idx""", as_dict=True):
        print("  IT|", r["item_code"], "|", r["qty"], "|", r["batch_no"])
    for r in frappe.db.sql(
            """SELECT name, creation FROM `tabVersion`
               WHERE ref_doctype='Delivery Note' AND docname='MAT-DN-2026-00537' ORDER BY creation""",
            as_dict=True):
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        d = json.loads(data)
        print("  V|", r["creation"])
        for ch in d.get("changed", [])[:20]:
            print("     ch:", str(ch)[:180])
        for ad in d.get("added", [])[:10]:
            print("     add:", str(ad)[:200])
        for rm in d.get("removed", [])[:10]:
            print("     rem:", str(rm)[:200])

    print()
    print("== 2) İADE BELGELERİ (DN is_return=1, MMŞ 0008) ==")
    print("  ", frappe.db.sql(
        """SELECT p.name, p.docstatus, p.posting_date, p.customer_name, c.qty
           FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE c.item_code='MMŞ 0008' AND p.is_return=1""", as_dict=True))

    print()
    print("== 3) MMŞ 0008 STOCK ENTRY DETAYLARI (3 fiş) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, p.stock_entry_type, p.purpose, c.qty, c.s_warehouse, c.t_warehouse
               FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code='MMŞ 0008' ORDER BY p.posting_date""", as_dict=True):
        print("  ", r["posting_date"], "|", r["name"], "|", r["stock_entry_type"], "|",
              r["qty"], "|", r["s_warehouse"], "->", r["t_warehouse"])

    print()
    print("== 4) SON 3 GÜN DN-00530-00570 TÜM İÇERİK (MM ailesi) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, c.item_code, c.qty
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE p.name BETWEEN 'MAT-DN-2026-00530' AND 'MAT-DN-2026-00570'
                 AND c.item_code LIKE 'MM%%' ORDER BY p.name, c.idx""", as_dict=True):
        print("  ", r["name"], "|ds=", r["docstatus"], "|", r["item_code"], "|", r["qty"])

    print()
    print("== 5) DN-00542 (SİLİNEN) TAM İÇERİK ==")
    rows = frappe.db.sql(
        """SELECT data, creation FROM `tabDeleted Document`
           WHERE deleted_name='MAT-DN-2026-00542' ORDER BY creation DESC LIMIT 1""", as_dict=True)
    for r in rows:
        d = json.loads(r["data"])
        print("  customer:", d.get("customer_name"), "| posting:", d.get("posting_date"),
              "| total_qty:", d.get("total_qty"))
        for it in (d.get("items") or []):
            print("  IT|", it.get("item_code"), "|", it.get("qty"), "|", it.get("batch_no"))