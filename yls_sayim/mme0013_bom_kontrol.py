import frappe

KOD = "MME 0013"


def execute():
    print("NOW|", frappe.utils.now())
    boms = frappe.db.sql("""SELECT name, is_default, is_active, docstatus FROM `tabBOM`
        WHERE item=%s ORDER BY creation DESC""", KOD, as_dict=True)
    for b in boms:
        doc = frappe.get_doc("BOM", b["name"])
        try:
            hs = doc.has_scrap_items()
        except Exception as e:
            hs = "HATA: " + repr(e)[:200]
        print("BOM|", b["name"], "| default=", b["is_default"], "| active=", b["is_active"], "| has_scrap_items=", hs)
        sec = doc.get("secondary_items") or []
        print("  SECONDARY_SAYI|", len(sec))
        for s in sec:
            print("  SECONDARY|", {k: s.get(k) for k in ("idx", "item_code", "item_name", "qty", "uom",
                  "secondary_item_type", "valuation_type", "rate", "amount")})
        for it in doc.items:
            nm = ((it.item_name or "") + " " + (it.item_code or "")).upper()
            if any(k in nm for k in ("HURDA", "FIRE", "SCRAP", "ATIK")):
                print("  SUPHELI_KALEM|", it.idx, "|", it.item_code, "|", it.item_name, "|", it.qty, it.uom)
        print("  KALEM_SAYISI|", len(doc.items))
    print("DEFAULT_BOM|", frappe.db.get_value("Item", KOD, "default_bom"))
    print("== DEPOLAR ==")
    for r in frappe.db.sql("""SELECT name, parent_warehouse, disabled FROM tabWarehouse
        WHERE disabled=0 ORDER BY name""", as_dict=True):
        print("WH|", dict(r))
    print("DONE|", frappe.utils.now())