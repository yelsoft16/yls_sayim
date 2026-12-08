import frappe, json


def execute():
    # Tüm ilgili kodların onaylı alış faturaları (tek sorguda)
    codes = frappe.db.sql("""
        SELECT DISTINCT sri.item_code
        FROM `tabStock Reconciliation` sr
        JOIN `tabStock Reconciliation Item` sri ON sri.parent = sr.name
        WHERE sr.docstatus=1 AND IFNULL(sri.qty,0)<>0 AND IFNULL(sri.valuation_rate,0)=0
    """, pluck=True)
    # Excel'den gelen kaynak kodlar da olabilir; hepsi aynı set içinde zaten
    pis = frappe.db.sql("""
        SELECT pi_item.item_code, pi.posting_date, pi.supplier,
               pi_item.base_net_rate, pi_item.qty, pi_item.base_net_amount,
               pi.name AS doc
        FROM `tabPurchase Invoice Item` pi_item
        JOIN `tabPurchase Invoice` pi ON pi.name = pi_item.parent
        WHERE pi.docstatus=1 AND pi_item.item_code IN %(codes)s
        ORDER BY pi_item.item_code, pi.posting_date, pi.name
    """, {"codes": list(codes)}, as_dict=True)

    # Item ad/grup map
    items = {i["item_code"]: i for i in frappe.db.sql(
        "SELECT item_code, item_name, item_group, disabled FROM `tabItem` WHERE item_code IN %(codes)s",
        {"codes": list(codes)}, as_dict=True)}

    out = {"pis": pis, "items": items,
           "pi_toplam": len(pis), "kod_sayisi": len(codes)}
    with open("/tmp/pi_dogrulama.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, default=str)
    print(f"PI_SATIR={len(pis)} KOD={len(codes)} OUT=/tmp/pi_dogrulama.json")