# -*- coding: utf-8 -*-
"""Müşteri bazlı satış + satış anı stok maliyeti raporu — HESAPLAMA. Salt okunur."""
import json
from collections import defaultdict

import frappe

J = "/tmp/karlilik.json"
BAS = "2026-10-20"


def execute():
    from frappe.utils import now, today
    ts = str(now())
    T = str(today())
    print("| NOW |", ts, "| TODAY |", T)

    rows = frappe.db.sql(
        """
        SELECT si.posting_date, si.name inv, si.customer, si.customer_name, si.currency, si.conversion_rate,
               si.is_return, si.update_stock,
               sii.idx, sii.item_code, sii.item_name, sii.qty, sii.uom, sii.conversion_factor, sii.stock_qty,
               sii.stock_uom, sii.net_rate, sii.base_net_rate, sii.net_amount, sii.base_net_amount,
               IFNULL(sii.delivery_note,'') dn
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.posting_date >= %s AND si.docstatus = 1
        ORDER BY si.posting_date, si.name, sii.idx
        """, (BAS,), as_dict=True)
    print("| SI_SATIR |", len(rows))

    sle_rows = frappe.db.sql(
        """
        SELECT voucher_no, item_code, actual_qty, valuation_rate, stock_value_difference,
               warehouse, name sle_name
        FROM `tabStock Ledger Entry`
        WHERE voucher_type='Delivery Note' AND posting_date >= %s AND docstatus=1 AND is_cancelled=0
        """, (BAS,), as_dict=True)
    print("| DN_SLE |", len(sle_rows))

    by_dn = defaultdict(list)
    for r in sle_rows:
        by_dn[(r["voucher_no"], r["item_code"])].append(r)

    # SI satırlarını (dn,item) bazında grupla
    si_by = defaultdict(list)
    for r in rows:
        si_by[(r["dn"], r["item_code"])].append(r)

    F = lambda x: float(x or 0)
    matched = {}  # (inv, idx) -> list of sle
    for key, lines in si_by.items():
        sles = list(by_dn.get(key, []))
        si_qtys = sorted(abs(F(x["qty"])) for x in lines)
        sle_qtys = sorted(abs(F(x["actual_qty"])) for x in sles)
        exact = (key[0] != "" and len(sles) > 0 and len(si_qtys) == len(sle_qtys)
                 and all(abs(a - b) < 0.001 for a, b in zip(si_qtys, sle_qtys)))
        if exact:
            used = set()
            for x in lines:
                q = abs(F(x["qty"]))
                for i, s in enumerate(sles):
                    if i not in used and abs(abs(F(s["actual_qty"])) - q) < 0.001:
                        matched[(x["inv"], x["idx"])] = [s]
                        used.add(i)
                        break
        else:
            for x in lines:
                matched[(x["inv"], x["idx"])] = sles  # ağırlıklı ortalama

    res = {"ts": ts, "T": T, "rows": []}
    for r in rows:
        qty = F(r["qty"])
        cf = F(r["conversion_factor"]) or 1.0
        sles = matched.get((r["inv"], r["idx"]), [])
        cost_unit = None
        svd_unit = None
        if sles and sum(abs(F(s["actual_qty"])) for s in sles) > 0:
            tot_q = sum(abs(F(s["actual_qty"])) for s in sles)
            cost_unit = sum(abs(F(s["actual_qty"])) * F(s["valuation_rate"]) for s in sles) / tot_q
            svd_unit = sum(abs(F(s["stock_value_difference"])) for s in sles) / tot_q
        stock_qty = F(r["stock_qty"])
        tot_cost = stock_qty * cost_unit if cost_unit is not None else None
        net_tl = F(r["base_net_amount"])
        profit = (net_tl - tot_cost) if tot_cost is not None else None
        margin = (profit / net_tl * 100) if (profit is not None and net_tl) else None
        flag = ""
        if cost_unit is not None and svd_unit is not None and abs(svd_unit - cost_unit) > max(1.0, cost_unit * 0.005):
            flag = "SVD_FARK"
        res["rows"].append({
            "date": str(r["posting_date"]), "inv": r["inv"], "cust": r["customer"],
            "cust_name": r["customer_name"] or r["customer"], "item": r["item_code"],
            "item_name": r["item_name"], "qty": qty, "uom": r["uom"], "cf": cf,
            "stock_qty": stock_qty, "stock_uom": r["stock_uom"],
            "net_rate": F(r["net_rate"]), "base_net_rate": F(r["base_net_rate"]),
            "net_amount": F(r["net_amount"]), "net_tl": net_tl,
            "cur": r["currency"], "fx": F(r["conversion_rate"]), "is_ret": int(r["is_return"] or 0),
            "dn": r["dn"], "cost_unit": cost_unit, "svd_unit": svd_unit,
            "cost_total": tot_cost, "profit": profit, "margin": margin, "flag": flag,
            "sle_used": [s["sle_name"] for s in sles],
        })

    print()
    print("### SATIR DETAYI")
    for x in res["rows"]:
        cu = f"{x['cost_unit']:,.4f}" if x["cost_unit"] is not None else "YOK"
        st = f"{x['cost_total']:,.2f}" if x["cost_total"] is not None else "YOK"
        pf = f"{x['profit']:,.2f}" if x["profit"] is not None else "YOK"
        mg = f"{x['margin']:,.1f}%" if x["margin"] is not None else "YOK"
        su = f"{x['svd_unit']:,.4f}" if x["svd_unit"] is not None else "YOK"
        print(f"| {x['date']} | {x['inv']} | {x['item']} | q:{x['qty']:,.0f} | satış:{x['net_tl']:,.2f} | rate:{cu} | svd/br:{su} | maliyet:{st} | kâr:{pf} | {mg} | {x['flag']}")

    # özetler
    tot_sale = sum(x["net_tl"] for x in res["rows"])
    tot_cost = sum(x["cost_total"] for x in res["rows"] if x["cost_total"] is not None)
    tot_profit = sum(x["profit"] for x in res["rows"] if x["profit"] is not None)
    print()
    print("| TOPLAM_SATIS |", f"{tot_sale:,.2f}")
    print("| TOPLAM_MALIYET |", f"{tot_cost:,.2f}")
    print("| TOPLAM_KAR |", f"{tot_profit:,.2f}", "| marj:", f"{tot_profit/tot_sale*100:.2f}%")
    print("| FATURA |", len({x['inv'] for x in res['rows']}), "| MUSTERI |", len({x['cust'] for x in res['rows']}),
          "| URUN |", len({x['item'] for x in res['rows']}))
    print("| MALIYET_YOK |", sum(1 for x in res["rows"] if x["cost_unit"] is None))
    print("| SVD_FARK |", sum(1 for x in res["rows"] if x["flag"]))

    # müşteri / ürün özet
    cust = defaultdict(lambda: {"name": "", "q": 0.0, "sale": 0.0, "cost": 0.0, "profit": 0.0, "n": 0})
    for x in res["rows"]:
        c = cust[x["cust"]]
        c["name"] = x["cust_name"]
        c["q"] += x["stock_qty"]
        c["sale"] += x["net_tl"]
        c["cost"] += x["cost_total"] or 0
        c["profit"] += x["profit"] or 0
        c["n"] += 1
    res["customers"] = [{"code": k, **v, "margin": (v["profit"] / v["sale"] * 100) if v["sale"] else 0}
                        for k, v in cust.items()]
    res["customers"].sort(key=lambda x: -x["sale"])

    prod = defaultdict(lambda: {"name": "", "uom": "", "q": 0.0, "sale": 0.0, "cost": 0.0, "profit": 0.0, "n": 0})
    for x in res["rows"]:
        p = prod[x["item"]]
        p["name"] = x["item_name"]
        p["uom"] = x["stock_uom"]
        p["q"] += x["stock_qty"]
        p["sale"] += x["net_tl"]
        p["cost"] += x["cost_total"] or 0
        p["profit"] += x["profit"] or 0
        p["n"] += 1
    res["products"] = [{"code": k, **v} for k, v in prod.items()]
    res["products"].sort(key=lambda x: -x["sale"])
    for p in res["products"]:
        p["avg_price"] = p["sale"] / p["q"] if p["q"] else 0
        p["avg_cost"] = p["cost"] / p["q"] if p["q"] else 0
        p["margin"] = p["profit"] / p["sale"] * 100 if p["sale"] else 0

    print()
    print("### MÜŞTERİ ÖZETİ")
    for c in res["customers"]:
        print(f"| {c['code']} | {c['name'][:40]} | adet:{c['q']:,.0f} | satış:{c['sale']:,.2f} | maliyet:{c['cost']:,.2f} | kâr:{c['profit']:,.2f} | {c['margin']:.1f}%")

    print()
    print("### ÜRÜN ÖZETİ")
    for p in res["products"]:
        print(f"| {p['code']} | {p['name'][:38]} | adet:{p['q']:,.0f} | ort fiyat:{p['avg_price']:,.2f} | ort maliyet:{p['avg_cost']:,.2f} | satış:{p['sale']:,.2f} | kâr:{p['profit']:,.2f} | {p['margin']:.1f}%")

    # kontroller
    inv_sum = frappe.db.sql(
        "SELECT SUM(base_net_total) s, COUNT(*) n FROM `tabSales Invoice` WHERE posting_date >= %s AND docstatus=1", (BAS,), as_dict=True)[0]
    print()
    print("| KONTROL1_SI_TOPLAM |", f"{float(inv_sum['s'] or 0):,.2f}", "| fatura:", inv_sum["n"], "| fark:", f"{float(inv_sum['s'] or 0) - tot_sale:,.2f}")
    print("| KONTROL2_MUSTERI_TOPLAM |", f"{sum(c['sale'] for c in res['customers']):,.2f}", "| fark:", f"{sum(c['sale'] for c in res['customers']) - tot_sale:,.2f}")
    print("| KONTROL3_URUN_TOPLAM |", f"{sum(p['sale'] for p in res['products']):,.2f}", "| fark:", f"{sum(p['sale'] for p in res['products']) - tot_sale:,.2f}")

    # iade kontrolü
    ret = frappe.db.sql(
        "SELECT COUNT(*) n FROM `tabSales Invoice` WHERE posting_date >= %s AND docstatus=1 AND is_return=1", (BAS,), as_dict=True)[0]["n"]
    print("| IADE |", ret)

    # eşleşmeyen DN
    dns = frappe.db.sql(
        """
        SELECT dn.name, dn.customer_name FROM `tabDelivery Note` dn
        WHERE dn.posting_date >= %s AND dn.docstatus=1
          AND dn.name NOT IN (SELECT DISTINCT sii.delivery_note FROM `tabSales Invoice Item` sii
                              JOIN `tabSales Invoice` si ON si.name=sii.parent
                              WHERE si.posting_date >= %s AND si.docstatus=1 AND IFNULL(sii.delivery_note,'')!='')
        """, (BAS, BAS), as_dict=True)
    print("| FATURASIZ_DN |", [(d["name"], d["customer_name"]) for d in dns])

    json.dump(res, open(J, "w"), ensure_ascii=False, default=str, indent=1)
    print("| JSON |", J)
    return {}