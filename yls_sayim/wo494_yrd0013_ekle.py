import frappe

WO = "MFG-WO-2026-00494"
KALEM = "YRD 0013"
QTY = 4.0
DEPO = "Yardımcı Malzeme - FURISAN"


def _cols(tab):
    return {c[0] for c in frappe.db.sql("""SELECT column_name FROM information_schema.columns
        WHERE table_name=%s""", tab)}


def _insert(tab, vals):
    cols = _cols(tab)
    v = {k: x for k, x in vals.items() if k in cols}
    keys = ", ".join(f"`{k}`" for k in v)
    ph = ", ".join(f"%({k})s" for k in v)
    frappe.db.sql(f"INSERT INTO `{tab}` ({keys}) VALUES ({ph})", v)


def execute():
    print("NOW|", frappe.utils.now())
    w = frappe.db.get_value("Work Order", WO, ["status", "docstatus", "qty", "bom_no",
        "production_item"], as_dict=True)
    print("WO|", dict(w) if w else "YOK")
    if not w:
        return
    if frappe.db.exists("Work Order Item", {"parent": WO, "item_code": KALEM}):
        print("DURDU| satir zaten var")
        return
    it = frappe.db.get_value("Item", KALEM, ["item_name", "stock_uom"], as_dict=True)
    vr = frappe.db.get_value("Bin", {"item_code": KALEM, "warehouse": DEPO}, "valuation_rate") or 0
    idx = frappe.db.sql("SELECT COALESCE(MAX(idx),0)+1 FROM `tabWork Order Item` WHERE parent=%s", WO)[0][0]
    now = frappe.utils.now()
    _insert("tabWork Order Item", {
        "name": frappe.generate_hash(length=10), "creation": now, "modified": now,
        "modified_by": "Administrator", "owner": "Administrator", "docstatus": 0, "idx": idx,
        "parent": WO, "parentfield": "required_items", "parenttype": "Work Order",
        "item_code": KALEM, "item_name": it.item_name, "required_qty": QTY,
        "transferred_qty": 0, "consumed_qty": 0, "rate": float(vr),
        "source_warehouse": DEPO})
    frappe.db.set_value("Work Order", WO, "modified", now, update_modified=False)
    frappe.db.commit()
    print("EKLENDI| idx:", idx, "| required:", QTY, "| rate:", float(vr))

    print("SON_SATIRLAR|")
    for r in frappe.db.sql("""SELECT idx, item_code, required_qty, transferred_qty, consumed_qty
        FROM `tabWork Order Item` WHERE parent=%s ORDER BY idx""", WO, as_dict=True):
        print("   WOITEM|", dict(r))
    print("WO_DURUM|", frappe.db.get_value("Work Order", WO, ["status", "docstatus", "qty",
        "produced_qty"], as_dict=True))
    try:
        frappe.clear_document_cache("Work Order", WO)
    except Exception:
        pass
    print("BITTI|", frappe.utils.now())