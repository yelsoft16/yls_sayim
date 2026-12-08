import json

import frappe


def execute():
    d = json.load(open("/tmp/mut2_calc.json"))
    combos = d["combos"]
    F = lambda x: float(x or 0)

    # SB with include_zero_stock_items=1
    from erpnext.stock.report.stock_balance.stock_balance import execute as sb
    comp = frappe.db.get_value("Company", {}, "name")
    cols, data = sb(frappe._dict({"company": comp, "from_date": d["BAS"], "to_date": d["T"],
                                  "include_zero_stock_items": 1}))
    sbm = {}
    for r in data:
        sbm[(r.get("item_code"), r.get("warehouse"))] = {"open": F(r.get("opening_qty")), "bal": F(r.get("bal_qty"))}
    print("| SB_ZERO_DAHIL_SATIR |", len(sbm))

    # Compare all 237 combos
    f_open, f_bal, miss = [], [], []
    for c in combos:
        k = (c["item"], c["wh"])
        s = sbm.get(k)
        if s is None:
            miss.append((c["item"], c["wh"], c["begin"], c["actual"]))
            continue
        if abs(s["open"] - c["begin"]) > 0.01:
            f_open.append((c["item"], c["wh"], c["begin"], s["open"]))
        if abs(s["bal"] - c["actual"]) > 0.01:
            f_bal.append((c["item"], c["wh"], c["actual"], s["bal"]))
    print("| OPEN_FARK |", len(f_open), "| BAL_FARK |", len(f_bal), "| MISS |", len(miss))
    for x in f_open[:10]:
        print("|   O |", x)
    for x in f_bal[:10]:
        print("|   B |", x)
    for x in miss[:10]:
        print("|   M |", x)

    # HM SU check in SB
    print("| HM_SU_SB |", sbm.get(("HM SU", "Hammadde - FURISAN")))

    # Total SB closing
    print("| SB_TOPLAM_KAPANIS |", f"{sum(v['bal'] for v in sbm.values()):,.2f}")
    print("| BIZIM_TOPLAM |", f"{sum(c['actual'] for c in combos):,.2f}")
    return {}