# -*- coding: utf-8 -*-
"""Vişne Konserve 5/1 Satış Raporu — HESAPLAMA. Salt okunur."""
import json
from collections import defaultdict

import frappe

J = "/tmp/visne51.json"
BAS, BIT = "2026-07-01", "2026-09-30"
CODES = ["MMV 0001", "MMV 0001-1", "MMV 0007"]


def execute():
    from frappe.utils import now
    ts = str(now())
    print("| NOW |", ts)

    codes_sql = "(" + ", ".join(f"'{c}'" for c in CODES) + ")"
    excl = frappe.db.sql(
        f"""
        SELECT si.docstatus, COUNT(DISTINCT si.name) n
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.docstatus IN (0,2) AND si.posting_date BETWEEN %s AND %s
          AND sii.item_code IN {codes_sql}
        GROUP BY si.docstatus
        """, (BAS, BIT), as_dict=True)
    print("| HARİÇ_TASLAK_IPTAL |", [(r["docstatus"], int(r["n"])) for r in excl])

    rows = frappe.db.sql(
        f"""
        SELECT si.posting_date, si.name inv, si.customer, si.customer_name,
               sii.item_code, sii.item_name, sii.qty, sii.uom,
               sii.net_rate, sii.base_net_rate, sii.net_amount, sii.base_net_amount,
               si.currency, si.conversion_rate, si.is_return
        FROM `tabSales Invoice Item` sii
        JOIN `tabSales Invoice` si ON si.name = sii.parent
        WHERE si.docstatus = 1 AND si.posting_date BETWEEN %s AND %s
          AND sii.item_code IN {codes_sql}
        ORDER BY si.posting_date, si.name, sii.idx
        """, (BAS, BIT), as_dict=True)
    print("| TOPLAM_SATIR |", len(rows))

    F = lambda x: float(x or 0)
    res = {"ts": ts, "rows": [], "bas": BAS, "bit": BIT}

    for r in rows:
        res["rows"].append({
            "date": str(r["posting_date"]), "inv": r["inv"], "cust": r["customer"],
            "cust_name": r["customer_name"] or r["customer"], "item": r["item_code"],
            "item_name": r["item_name"], "qty": F(r["qty"]), "uom": r["uom"],
            "net_rate": F(r["net_rate"]), "base_net_rate": F(r["base_net_rate"]),
            "net_amount": F(r["net_amount"]), "base_net_amount": F(r["base_net_amount"]),
            "cur": r["currency"], "fx": F(r["conversion_rate"]), "is_ret": int(r["is_return"] or 0),
        })

    # özet fonksiyonları
    def agg(rws):
        gq = sum(x["qty"] for x in rws if x["qty"] > 0)
        rq = sum(-x["qty"] for x in rws if x["qty"] < 0)
        gt = sum(x["base_net_amount"] for x in rws if x["qty"] > 0)
        rt = sum(-x["base_net_amount"] for x in rws if x["qty"] < 0)
        invs = {x["inv"] for x in rws}
        custs = {x["cust"] for x in rws}
        return {"gross_q": gq, "ret_q": rq, "net_q": gq - rq, "gross_t": gt, "ret_t": rt,
                "net_t": gt - rt, "n_inv": len(invs), "n_cust": len(custs)}

    # kod bazında aylık
    for code in CODES:
        cr = [x for x in res["rows"] if x["item"] == code]
        if not cr:
            print(f"| KOD | {code} | dönemde satış YOK")
            continue
        print(f"| KOD | {code} | satır={len(cr)} | aylık:")
        for m in ("2026-07", "2026-08", "2026-09"):
            mr = [x for x in cr if x["date"][:7] == m]
            if not mr:
                continue
            a = agg(mr)
            print(f"|   {m} | brüt:{a['gross_q']:,.0f} | iade:{a['ret_q']:,.0f} | net:{a['net_q']:,.0f} | "
                  f"brütTL:{a['gross_t']:,.2f} | iadeTL:{a['ret_t']:,.2f} | netTL:{a['net_t']:,.2f} | "
                  f"fatura:{a['n_inv']} | müşteri:{a['n_cust']}")

    # MMV 0001-1 detay hesaplar (ana ürün)
    main = [x for x in res["rows"] if x["item"] == "MMV 0001-1"]
    res["main"] = agg(main)

    # müşteri bazında (ana kod)
    cust = defaultdict(lambda: {"q7": 0.0, "q8": 0.0, "q9": 0.0, "net_q": 0.0, "net_t": 0.0,
                                "name": "", "ret_q": 0.0, "gross_q": 0.0})
    for x in main:
        c = cust[x["cust"]]
        c["name"] = x["cust_name"]
        m = x["date"][5:7]
        if x["qty"] > 0:
            c["gross_q"] += x["qty"]
            if m == "07":
                c["q7"] += x["qty"]
            elif m == "08":
                c["q8"] += x["qty"]
            elif m == "09":
                c["q9"] += x["qty"]
        else:
            c["ret_q"] += -x["qty"]
        c["net_t"] += x["base_net_amount"]
    for c in cust.values():
        c["net_q"] = c["gross_q"] - c["ret_q"]
    res["customers"] = [{"code": k, **v} for k, v in cust.items()]
    res["customers"].sort(key=lambda x: -x["net_t"])

    print("| MÜŞTERİ_SAYI |", len(res["customers"]))
    for c in res["customers"][:12]:
        print(f"|   {c['code']} | {c['name'][:40]} | 07:{c['q7']:,.0f} | 08:{c['q8']:,.0f} | 09:{c['q9']:,.0f} | net:{c['net_q']:,.0f} | netTL:{c['net_t']:,.2f}")

    # iadeler
    rets = [x for x in main if x["qty"] < 0]
    print("| İADELER |", len(rets))
    for x in rets:
        print(f"|   {x['date']} | {x['inv']} | {x['cust']} | {x['cust_name'][:36]} | {x['qty']} | TL:{x['base_net_amount']:,.2f}")

    # doğrulamalar
    msum_q = sum(agg([x for x in main if x["date"][:7] == m])["net_q"] for m in ("2026-07", "2026-08", "2026-09"))
    csum_t = sum(c["net_t"] for c in res["customers"])
    dsum_t = sum(x["base_net_amount"] for x in main)
    print("| DOGRULAMA | aylık net q toplam:", f"{msum_q:,.0f}", "== ana net_q:", f"{res['main']['net_q']:,.0f}", "| fark:", msum_q - res["main"]["net_q"])
    print("| DOGRULAMA2 | müşteri netTL toplam:", f"{csum_t:,.2f}", "== ana netTL:", f"{res['main']['net_t']:,.2f}", "| fark:", csum_t - res["main"]["net_t"])
    print("| DOGRULAMA3 | detay netTL toplam:", f"{dsum_t:,.2f}", "| fark:", dsum_t - res["main"]["net_t"])

    # dövizli
    fx = [x for x in main if x["cur"] != "TRY"]
    print("| DÖVİZLİ |", len(fx))
    for x in fx:
        print(f"|   {x['date']} | {x['inv']} | {x['cur']} kur:{x['fx']} | net_rate:{x['net_rate']} | net_amount:{x['net_amount']:,.2f} | TL:{x['base_net_amount']:,.2f}")

    # eski kod ve furikon detay
    eski = [x for x in res["rows"] if x["item"] == "MMV 0001"]
    for x in eski:
        print(f"| ESKİ_KOD | {x['date']} | {x['inv']} | {x['cust']} | {x['cust_name'][:40]} | {x['qty']} | {x['base_net_amount']:,.2f}")
    fur = [x for x in res["rows"] if x["item"] == "MMV 0007"]
    res["furikon"] = agg(fur)
    print("| FURİKON |", {k: round(v, 2) if isinstance(v, float) else v for k, v in res["furikon"].items()})
    for x in fur:
        print(f"|   F | {x['date']} | {x['inv']} | {x['cust']} | {x['cust_name'][:30]} | {x['qty']} | {x['base_net_amount']:,.2f}")

    json.dump(res, open(J, "w"), ensure_ascii=False, default=str, indent=1)
    print("| JSON |", J)
    return {}