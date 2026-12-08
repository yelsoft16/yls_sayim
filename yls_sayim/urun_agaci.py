# -*- coding: utf-8 -*-
"""Ürün ağacı (BOM) yazdır."""
import frappe


def bom_of(item):
    return frappe.db.get_value("BOM", {"item": item, "docstatus": 1, "is_active": 1},
                               ["name", "quantity", "uom", "is_default"], as_dict=True)


def dal(item, seviye=0, max_seviye=2, out=None):
    if out is None:
        out = []
    b = bom_of(item)
    pad = "   " * seviye
    if not b:
        return out
    out.append((seviye, b["name"], item, frappe.db.get_value("Item", item, "item_name") or "",
                b["quantity"], b["uom"], "", "", ""))
    for r in frappe.db.sql("""SELECT item_code, item_name, qty, uom, rate, amount, stock_qty
        FROM `tabBOM Item` WHERE parent=%s ORDER BY idx""", b["name"], as_dict=True):
        out.append((seviye + 1, "", r["item_code"], r["item_name"], r["qty"], r["uom"],
                    r["rate"], r["amount"], r["stock_qty"]))
        if seviye + 1 < max_seviye and bom_of(r["item_code"]):
            dal(r["item_code"], seviye + 1, max_seviye, out)
    return out


def execute():
    for it in ("MME 0001", "MME 0003"):
        name = frappe.db.get_value("Item", it, "item_name")
        print("=" * 90)
        print(it, "|", name, "| stok:", frappe.db.get_value("Item", it, "stock_uom"))
        rows = dal(it)
        if not rows:
            print("  BOM yok")
        for s, bom, code, ad, qty, uom, rate, amt, sq in rows:
            print("%s%-26s %-10s %-46s %10s %-6s %12s %14s" % (
                "   " * s, (bom or ""), code, (ad or "")[:44], qty, uom,
                ("%.4f" % float(rate)) if rate not in (None, "") else "",
                ("%.2f" % float(amt)) if amt not in (None, "") else ""))
    return {}