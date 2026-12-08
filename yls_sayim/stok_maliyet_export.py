# -*- coding: utf-8 -*-
"""Şablon kalemleri için veri ihracı: stok, parti, son alış, BOM ağacı."""
import json

import frappe

OUT = "/tmp/stok_data.json"
TPL = "/tmp/tpl_rows.json"


def execute():
    rows = json.load(open(TPL))
    items = [r["code"] for r in rows]
    items = list(dict.fromkeys(items))

    data = {"items": {}, "boms": {}, "today": frappe.utils.nowdate()}

    # --- stok ve parti kırılımı
    for it in items:
        q = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) q, IFNULL(SUM(stock_value),0) v FROM tabBin WHERE item_code=%s", it, as_dict=True)[0]
        data["items"][it] = {"qty": float(q["q"]), "value": float(q["v"]),
                             "batches": [], "last_pi": None}

    # parti bazında son bakiye
    b = frappe.db.sql("""
        SELECT item_code, batch_no, qty_after_transaction qat, valuation_rate vr, posting_date, posting_time
        FROM (
            SELECT item_code, batch_no, qty_after_transaction, valuation_rate, posting_date, posting_time, creation,
                   ROW_NUMBER() OVER (PARTITION BY item_code, batch_no ORDER BY posting_date DESC, posting_time DESC, creation DESC) rn
            FROM `tabStock Ledger Entry`
            WHERE is_cancelled=0 AND IFNULL(batch_no,'')<>'' AND item_code IN %(items)s
        ) x WHERE rn=1
    """, {"items": tuple(items)}, as_dict=True)
    for x in b:
        if x["item_code"] in data["items"]:
            data["items"][x["item_code"]]["batches"].append(
                {"batch": x["batch_no"], "qty": float(x["qat"] or 0), "vr": float(x["vr"] or 0)})

    # --- son onaylı alış faturası
    pi = frappe.db.sql("""
        SELECT pii.item_code, pii.rate, pii.qty, pii.uom, pii.conversion_factor, pii.stock_qty,
               p.name, p.posting_date, p.currency, p.conversion_rate, p.supplier
        FROM `tabPurchase Invoice Item` pii
        JOIN `tabPurchase Invoice` p ON p.name = pii.parent
        WHERE p.docstatus=1 AND pii.item_code IN %(items)s
        ORDER BY p.posting_date DESC, p.creation DESC
    """, {"items": tuple(items)}, as_dict=True)
    for x in pi:
        d = data["items"].get(x["item_code"])
        if d and d["last_pi"] is None:
            d["last_pi"] = {"inv": x["name"], "date": str(x["posting_date"]), "rate": float(x["rate"] or 0),
                            "qty": float(x["qty"] or 0), "uom": x["uom"], "cf": float(x["conversion_factor"] or 1),
                            "currency": x["currency"], "fx": float(x["conversion_rate"] or 1)}

    # --- BOM ağacı (özyinelemeli)
    todo = set(items)
    seen = set()
    while todo:
        it = todo.pop()
        if it in seen:
            continue
        seen.add(it)
        bom = frappe.db.sql("""
            SELECT name FROM tabBOM WHERE item=%s AND docstatus=1 AND is_active=1
            ORDER BY is_default DESC, creation DESC LIMIT 1
        """, it, as_dict=True)
        if not bom:
            continue
        b = frappe.get_doc("BOM", bom[0]["name"])
        kalem = []
        for x in b.items:
            kalem.append({"code": x.item_code, "qty": float(x.qty), "uom": x.uom,
                          "rate": float(x.rate or 0), "amount": float(x.amount or 0),
                          "stock_qty": float(getattr(x, "stock_qty", 0) or 0),
                          "cf": float(getattr(x, "conversion_factor", 1) or 1)})
            if x.item_code not in seen:
                todo.add(x.item_code)
        data["boms"][it] = {"name": b.name, "qty": float(b.quantity), "uom": b.uom,
                            "rm": float(b.raw_material_cost or 0), "op": float(b.operating_cost or 0),
                            "total": float(b.total_cost or 0), "items": kalem,
                            "operations": [{"op": o.operation, "time": float(o.time_in_mins or 0),
                                            "cost": float(o.operating_cost or 0)} for o in (b.operations or [])]}

    # BOM bileşenlerinin de son alışı ve stoğu
    extra = [k for k in seen if k not in data["items"]]
    if extra:
        pi2 = frappe.db.sql("""
            SELECT pii.item_code, pii.rate, pii.qty, pii.uom, pii.conversion_factor,
                   p.name, p.posting_date, p.currency, p.conversion_rate
            FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` p ON p.name=pii.parent
            WHERE p.docstatus=1 AND pii.item_code IN %(items)s
            ORDER BY p.posting_date DESC, p.creation DESC
        """, {"items": tuple(extra)}, as_dict=True)
        for x in pi2:
            d = data["items"].setdefault(x["item_code"], {"qty": 0, "value": 0, "batches": [], "last_pi": None})
            if d["last_pi"] is None:
                d["last_pi"] = {"inv": x["name"], "date": str(x["posting_date"]), "rate": float(x["rate"] or 0),
                                "qty": float(x["qty"] or 0), "uom": x["uom"], "cf": float(x["conversion_factor"] or 1),
                                "currency": x["currency"], "fx": float(x["conversion_rate"] or 1)}
        for it in extra:
            if it not in data["items"]:
                data["items"][it] = {"qty": 0, "value": 0, "batches": [], "last_pi": None}

    # item meta
    meta = frappe.db.sql("SELECT name, item_name, item_group, stock_uom, is_stock_item FROM tabItem WHERE name IN %(items)s",
                         {"items": tuple(seen)}, as_dict=True)
    data["meta"] = {m["name"]: {"name": m["item_name"], "group": m["item_group"], "uom": m["stock_uom"]} for m in meta}

    json.dump(data, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("items:", len(data["items"]), "| bom:", len(data["boms"]), "| dosya:", OUT)
    return {}