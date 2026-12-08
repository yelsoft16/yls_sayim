# -*- coding: utf-8 -*-
"""Üretim kontrolü veri ihracı (01.10.2026 - bugün)."""
import json

import frappe

D0, D1 = "2026-10-01", "2026-11-05"
OUT = "/tmp/uretim_kontrol.json"


def execute():
    data = {"period": [D0, D1], "se": [], "details": [], "bom_zero": [], "cancelled": []}

    ses = frappe.db.sql("""
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, se.bom_no, se.fg_completed_qty,
               se.total_incoming_value, se.total_outgoing_value, se.total_additional_costs, se.docstatus,
               se.owner, se.creation
        FROM `tabStock Entry` se
        WHERE se.purpose='Manufacture' AND se.posting_date BETWEEN %s AND %s
        ORDER BY se.posting_date, se.name
    """, (D0, D1), as_dict=True)

    for s in ses:
        fg = frappe.db.sql("""SELECT item_code, item_name, qty, uom, valuation_rate, amount, idx, t_warehouse
            FROM `tabStock Entry Detail` WHERE parent=%s AND is_finished_item=1""", s["name"], as_dict=True)
        s["fg"] = fg[0] if fg else None
        data["se"].append({k: (str(v) if k in ("posting_date", "creation", "posting_time") else v) for k, v in s.items()})
        if s["docstatus"] != 1:
            data["cancelled"].append({"name": s["name"], "date": str(s["posting_date"]), "docstatus": s["docstatus"],
                                      "work_order": s["work_order"], "value": s["total_incoming_value"]})

    det = frappe.db.sql("""
        SELECT d.parent, se.posting_date, se.work_order, se.bom_no, se.docstatus, d.idx, ditem.item_code,
               d.item_code, d.item_name, d.qty, d.uom, d.s_warehouse, d.t_warehouse, d.valuation_rate,
               d.amount, d.basic_rate, d.is_finished_item, d.batch_no
        FROM `tabStock Entry Detail` d
        JOIN `tabStock Entry` se ON se.name=d.parent
        LEFT JOIN `tabStock Entry Detail` ditem ON ditem.parent=d.parent AND ditem.is_finished_item=1
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND se.posting_date BETWEEN %s AND %s
        ORDER BY se.posting_date, se.name, d.idx
    """, (D0, D1), as_dict=True)

    # bileşen stok değeri ve son alış
    codes = sorted({d["item_code"] for d in det})
    binv = {r["item_code"]: {"qty": float(r["q"]), "value": float(r["v"])}
            for r in frappe.db.sql("""SELECT item_code, SUM(actual_qty) q, SUM(stock_value) v FROM tabBin
                                      WHERE item_code IN %(c)s GROUP BY item_code""", {"c": tuple(codes)}, as_dict=True)}
    pi = {}
    for r in frappe.db.sql("""SELECT pii.item_code, pii.rate, pii.uom, pii.conversion_factor, p.posting_date
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` p ON p.name=pii.parent
        WHERE p.docstatus=1 AND pii.item_code IN %(c)s ORDER BY p.posting_date DESC, p.creation DESC""",
        {"c": tuple(codes)}, as_dict=True):
        if r["item_code"] not in pi:
            pi[r["item_code"]] = {"rate": float(r["rate"] or 0), "date": str(r["posting_date"]), "uom": r["uom"],
                                  "cf": float(r["conversion_factor"] or 1)}

    # BOM kalem rate haritası
    boms = {}
    for b in frappe.db.sql("""SELECT parent, item_code, rate, amount, qty FROM `tabBOM Item`
        WHERE parent IN (SELECT DISTINCT bom_no FROM `tabStock Entry` WHERE purpose='Manufacture'
                         AND posting_date BETWEEN %s AND %s AND IFNULL(bom_no,'')<>'')""", (D0, D1), as_dict=True):
        boms.setdefault(b["parent"], {})[b["item_code"]] = {"rate": float(b["rate"] or 0), "amount": float(b["amount"] or 0)}

    for d in det:
        c = d["item_code"]
        d2 = {k: (str(v) if k == "posting_date" else v) for k, v in d.items()}
        d2["bin_qty"] = binv.get(c, {}).get("qty", 0)
        d2["bin_value"] = binv.get(c, {}).get("value", 0)
        d2["pi"] = pi.get(c)
        d2["bom_rate"] = (boms.get(d["bom_no"]) or {}).get(c, {}).get("rate")
        data["details"].append(d2)

    # BOM sıfır kalemleri
    for x in frappe.db.sql("""
        SELECT bi.parent, bi.item_code, bi.item_name, bi.qty, bi.uom, bi.rate, bi.amount, b.item, b.quantity
        FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
        WHERE b.docstatus=1 AND bi.qty>0 AND (IFNULL(bi.rate,0)=0 OR IFNULL(bi.amount,0)=0)
          AND bi.parent IN (SELECT DISTINCT bom_no FROM `tabStock Entry` WHERE purpose='Manufacture'
                             AND posting_date BETWEEN %s AND %s AND IFNULL(bom_no,'')<>'')
    """, (D0, D1), as_dict=True):
        x2 = dict(x)
        x2["bin_qty"] = binv.get(x["item_code"], {}).get("qty", 0)
        x2["bin_value"] = binv.get(x["item_code"], {}).get("value", 0)
        x2["pi"] = pi.get(x["item_code"])
        data["bom_zero"].append(x2)

    json.dump(data, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("SE:", len(data["se"]), "| detay:", len(data["details"]), "| BOM sıfır:", len(data["bom_zero"]),
          "| iptal:", len(data["cancelled"]))
    return {}