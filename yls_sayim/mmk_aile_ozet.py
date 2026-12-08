import frappe


def execute():
    kodlar = ["MMK 0019", "MMK 0020", "MMK 0010", "MMK 0009", "MMK 0038", "MMK 0015", "MMK 0004"]
    ph = ",".join(["%s"] * len(kodlar))

    dn = frappe.db.sql(
        f"""SELECT dni.item_code, DATE_FORMAT(dn.posting_date,'%%Y-%%m') ay, dn.docstatus, dn.is_return,
                   SUM(dni.qty) qty, COUNT(DISTINCT dn.name) evrak
            FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
            WHERE dni.item_code IN ({ph}) AND dn.posting_date >= '2026-05-01'
            GROUP BY dni.item_code, ay, dn.docstatus, dn.is_return
            ORDER BY dni.item_code, ay, dn.docstatus""", kodlar, as_dict=True)
    print("DN_DETAY|")
    for r in dn:
        print("  ", r["item_code"], "|", r["ay"], "|ds=", r["docstatus"], "|ret=", r["is_return"],
              "|qty=", r["qty"], "|evrak=", r["evrak"])

    # Sadece onaylı, iade ayrımıyla özet
    ozet = frappe.db.sql(
        f"""SELECT dni.item_code,
                   SUM(CASE WHEN dn.is_return=0 THEN dni.qty ELSE 0 END) net_satis,
                   SUM(CASE WHEN dn.is_return=1 THEN dni.qty ELSE 0 END) iade,
                   COUNT(DISTINCT dn.name) evrak
            FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
            WHERE dni.item_code IN ({ph}) AND dn.posting_date >= '2026-05-01' AND dn.docstatus=1
            GROUP BY dni.item_code ORDER BY dni.item_code""", kodlar, as_dict=True)
    print("DN_OZET_ONAYLI|")
    for r in ozet:
        print("  ", r["item_code"], "|net=", r["net_satis"], "|iade=", r["iade"], "|evrak=", r["evrak"])