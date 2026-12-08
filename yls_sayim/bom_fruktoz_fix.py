import frappe
from frappe.utils import flt


def execute():
    print("NOW|", frappe.utils.now())
    BOM = "BOM-YMM 0019-002"
    ITEM = "YHM 0004"
    NEW_RATE = 29.0

    print("ITEM|", frappe.db.get_value("Item", ITEM, ["item_name", "stock_uom"], as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code=%s AND actual_qty != 0",
        ITEM, as_dict=True))

    print("-- son alım kanıtı --")
    prs = frappe.db.sql(
        """SELECT c.rate FROM `tabPurchase Receipt Item` c JOIN `tabPurchase Receipt` p ON p.name=c.parent
           WHERE c.item_code=%s AND p.docstatus=1 ORDER BY p.posting_date DESC LIMIT 3""",
        ITEM, pluck=True)
    print("PR_RATES|", prs)
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, c.rate, c.qty FROM `tabPurchase Receipt Item` c
               JOIN `tabPurchase Receipt` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=1 ORDER BY p.posting_date DESC LIMIT 3""",
            ITEM, as_dict=True):
        print("PR|", r)

    if prs and any(abs(flt(r) - 29.0) > 3 for r in prs):
        print("DURDU| son alış fiyatları 29 dışında:", prs)
        return

    rows = frappe.db.sql(
        "SELECT * FROM `tabBOM Item` WHERE parent=%s AND item_code=%s", (BOM, ITEM), as_dict=True)
    if len(rows) != 1:
        print("DURDU| satır yok/çok")
        return
    row = rows[0]
    old_rate = flt(row.get("rate")); old_amt = flt(row.get("amount"))
    print("ROW_BEFORE| qty:", row.get("qty"), "rate:", old_rate, "amount:", old_amt)
    if abs(old_rate - 8009.0) > 0.5:
        print("DURDU| rate beklenen 8009 değil:", old_rate)
        return

    b = frappe.get_doc("BOM", BOM)
    print("BOM_BEFORE|", {k: b.get(k) for k in
          ("raw_material_cost", "total_cost", "base_raw_material_cost", "base_total_cost")})

    new_amt = flt(row.get("qty")) * NEW_RATE
    delta = new_amt - old_amt
    upd = {"rate": NEW_RATE, "amount": new_amt}
    if "base_rate" in row:
        upd["base_rate"] = NEW_RATE
    if "base_amount" in row:
        upd["base_amount"] = new_amt
    frappe.db.set_value("BOM Item", row["name"], upd)

    meta = frappe.get_meta("BOM")
    for f in ("raw_material_cost", "total_cost", "base_raw_material_cost", "base_total_cost"):
        if meta.has_field(f):
            v = b.get(f)
            if v is not None:
                frappe.db.set_value("BOM", BOM, f, flt(v) + delta)
    frappe.db.commit()

    after_row = frappe.db.get_value("BOM Item", row["name"], ["rate", "amount"], as_dict=True)
    print("ROW_AFTER|", after_row)
    b2 = frappe.get_doc("BOM", BOM)
    print("BOM_AFTER|", {k: b2.get(k) for k in
          ("raw_material_cost", "total_cost", "base_raw_material_cost", "base_total_cost")})
    s = frappe.db.sql("SELECT COALESCE(SUM(amount),0) s FROM `tabBOM Item` WHERE parent=%s", BOM)[0][0]
    print("SUM_ITEMS|", s, "| RM:", b2.get("raw_material_cost"))

    b2.add_comment("Comment",
        "FRUKTOZ (YHM 0004) birim fiyatı 8.009 -> 29 TL/kg olarak düzeltildi. "
        "Kaynak: 01.10.2026 hatalı stok girişinin (MAT-STE-2026-00737) stok değerini şişirmesi; "
        "kayıtlı son alım fiyatı esas alındı.")
    frappe.db.commit()
    print("COMMENT| ok")

    oth = frappe.db.sql(
        "SELECT DISTINCT parent FROM `tabBOM Item` WHERE item_code=%s AND rate > 100 ORDER BY parent",
        ITEM, pluck=True)
    print("DIGER_BOM| n=%d" % len(oth), oth)
    print("BITTI|", frappe.utils.now())