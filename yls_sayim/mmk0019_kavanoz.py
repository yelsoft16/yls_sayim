import frappe


def execute():
    # 1) MMK 0019 kart bilgisi
    print("KART|", frappe.db.sql(
        """SELECT name, item_name, creation, modified, modified_by, disabled, has_batch_no
           FROM `tabItem` WHERE name='MMK 0019'""", as_dict=True))
    print("BIN0019|", frappe.db.sql(
        "SELECT * FROM `tabBin` WHERE item_code='MMK 0019'", as_dict=True))
    print("SLE0019|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code='MMK 0019'", as_dict=True))

    # 2) Tüm DN/SI satırlarında 'KAVANOZ' içeren item_name (kod ne olursa)
    dn = frappe.db.sql(
        """SELECT dni.item_code, dni.item_name, DATE_FORMAT(dn.posting_date,'%%Y-%%m') ay,
                  SUM(dni.qty) qty, COUNT(*) c
           FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dn.docstatus=1 AND dni.item_name LIKE '%%KAVANOZ%%'
           GROUP BY dni.item_code, dni.item_name, ay ORDER BY ay""", as_dict=True)
    print("DN_KAVANOZ|", len(dn))
    for r in dn:
        print("  ", r["item_code"], "|", r["item_name"], "|", r["ay"], "|qty=", r["qty"], "|satir=", r["c"])

    si = frappe.db.sql(
        """SELECT sii.item_code, sii.item_name, DATE_FORMAT(si.posting_date,'%%Y-%%m') ay,
                  SUM(sii.qty) qty, COUNT(*) c
           FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE si.docstatus=1 AND sii.item_name LIKE '%%KAVANOZ%%'
           GROUP BY sii.item_code, sii.item_name, ay ORDER BY ay""", as_dict=True)
    print("SI_KAVANOZ|", len(si))
    for r in si:
        print("  ", r["item_code"], "|", r["item_name"], "|", r["ay"], "|qty=", r["qty"], "|satir=", r["c"])

    # 3) MMK 0019 için tüm doküman tiplerinde satır var mı (taslak/iptal dahil)
    for dt, child in [("Delivery Note Item", "Delivery Note"), ("Sales Invoice Item", "Sales Invoice"),
                      ("Purchase Receipt Item", "Purchase Receipt"), ("Purchase Invoice Item", "Purchase Invoice"),
                      ("Stock Entry Detail", "Stock Entry")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.posting_date, c.qty
                FROM `tab{dt}` c JOIN `tab{parent}` p ON p.name=c.parent
                WHERE c.item_code='MMK 0019' ORDER BY p.posting_date""".replace("{parent}", dt if False else child),
            as_dict=True) if False else frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.posting_date, c.qty
                FROM `tab{dt}` c JOIN `tab{child}` p ON p.name=c.parent
                WHERE c.item_code='MMK 0019' ORDER BY p.posting_date""",
            as_dict=True)
        print(f"DOC_{dt}|", rows)