import frappe


def execute():
    kod = "MMK 0019"

    # 1) Delivery Note aylık (Mayıs 2026'dan itibaren)
    dn = frappe.db.sql(
        """SELECT DATE_FORMAT(dn.posting_date, '%%Y-%%m') ay, dn.is_return,
                  SUM(dni.qty) qty, COUNT(DISTINCT dn.name) evrak
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dn.docstatus = 1 AND dni.item_code = %s AND dn.posting_date >= '2026-05-01'
           GROUP BY ay, dn.is_return ORDER BY ay""",
        kod, as_dict=True)
    print("DN|")
    for r in dn:
        print("  ", r["ay"], "|return=", r["is_return"], "|qty=", r["qty"], "|evrak=", r["evrak"])
    toplam = sum(r["qty"] for r in dn)
    print("DN_TOPLAM|", toplam)

    # 2) Sales Invoice aylık (karşılaştırma/iade)
    si = frappe.db.sql(
        """SELECT DATE_FORMAT(si.posting_date, '%%Y-%%m') ay, si.is_return,
                  SUM(sii.qty) qty, COUNT(DISTINCT si.name) evrak
           FROM `tabSales Invoice Item` sii
           JOIN `tabSales Invoice` si ON si.name = sii.parent
           WHERE si.docstatus = 1 AND sii.item_code = %s AND si.posting_date >= '2026-05-01'
           GROUP BY ay, si.is_return ORDER BY ay""",
        kod, as_dict=True)
    print("SI|")
    for r in si:
        print("  ", r["ay"], "|return=", r["is_return"], "|qty=", r["qty"], "|evrak=", r["evrak"])

    # 3) İlk/son hareket tarihi
    ar = frappe.db.sql(
        """SELECT MIN(dn.posting_date) mn, MAX(dn.posting_date) mx
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dn.docstatus=1 AND dni.item_code=%s""", kod, as_dict=True)
    print("ARALIK|", ar)

    # 4) Taslak/iptal DN var mı
    taslak = frappe.db.sql(
        """SELECT dn.name, dn.docstatus, dn.posting_date, SUM(dni.qty) qty
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code=%s AND dn.docstatus != 1
           GROUP BY dn.name, dn.docstatus, dn.posting_date ORDER BY dn.posting_date""",
        kod, as_dict=True)
    print("TASLAK_IPTAL|", taslak)