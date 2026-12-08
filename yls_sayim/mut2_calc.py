# -*- coding: utf-8 -*-
"""Stok-Üretim-Satış Mutabakatı — HESAPLAMA (qat yöntemi). Salt okunur."""
import json
from collections import defaultdict

import frappe

J = "/tmp/mut2_calc.json"
BAS = "2026-06-01"


def execute():
    from frappe.utils import now, today
    T = str(today())
    ts = str(now())
    F = lambda x: float(x or 0)

    print("| NOW |", ts, "| PERIOD |", BAS, "->", T)

    rows = frappe.db.sql(
        """
        SELECT item_code, warehouse, posting_date, posting_time, creation,
               voucher_type, voucher_no, actual_qty, qty_after_transaction
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND docstatus = 1
        ORDER BY item_code, warehouse, posting_date, posting_time, creation
        """, as_dict=True)
    print("| SLE_AKTIF_TUM |", len(rows))

    fut = frappe.db.sql(
        "SELECT COUNT(*) n FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1 AND posting_date > %s",
        (T,), as_dict=True)[0]["n"]
    canc = frappe.db.sql(
        "SELECT COUNT(*) n FROM `tabStock Ledger Entry` WHERE is_cancelled=1 AND docstatus=1 AND posting_date>=%s AND posting_date<=%s",
        (BAS, T), as_dict=True)[0]["n"]
    print("| ILERI_TARIH |", fut, "| IPTAL_SLE_DONEM |", canc)

    chains = defaultdict(list)
    for r in rows:
        chains[(r["item_code"], r["warehouse"])].append(r)
    print("| KOMBINASYON_TUM |", len(chains))

    se_names = sorted({r["voucher_no"] for r in rows if r["voucher_type"] == "Stock Entry"})
    se_info = {}
    for i in range(0, len(se_names), 300):
        for x in frappe.db.sql(
            "SELECT name, purpose, work_order, stock_entry_type FROM `tabStock Entry` WHERE name IN %(n)s",
            {"n": se_names[i:i + 300]}, as_dict=True):
            se_info[x["name"]] = x

    items = {x["name"]: x for x in frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom FROM `tabItem`", as_dict=True)}
    bins = {(x["item_code"], x["warehouse"]): F(x["actual_qty"])
            for x in frappe.db.sql("SELECT item_code, warehouse, actual_qty FROM `tabBin`", as_dict=True)}

    combos, reco_rows, prod_rows, neg_rows, breaks, reco_anom = [], [], [], [], [], []
    tot_sum_act_mismatch = 0

    for (item, wh), ch in chains.items():
        it = items.get(item, {})
        uom = it.get("stock_uom", "")
        group = it.get("item_group", "")
        iname = it.get("item_name", "")

        begin, begin_dt, prev, last_qat = 0.0, "", 0.0, 0.0
        buckets = defaultdict(float)
        first_neg, min_qat = None, None
        sum_act_all = 0.0

        for r in ch:
            q, a = F(r["qty_after_transaction"]), F(r["actual_qty"])
            sum_act_all += a
            if str(r["posting_date"]) < BAS:
                begin, begin_dt = q, f"{r['posting_date']} {str(r['posting_time'])[:8]}"
                prev = last_qat = q
                continue
            vt, vn = r["voucher_type"], r["voucher_no"]
            if vt == "Stock Reconciliation":
                eff = q - prev
                buckets["reco"] += eff
                reco_rows.append({"item": item, "wh": wh, "date": str(r["posting_date"]),
                                  "time": str(r["posting_time"])[:8], "vn": vn,
                                  "before": prev, "after": q, "act": a, "eff": eff})
                if abs(a) > 0.0001 and abs(q - prev - a) > 0.01:
                    reco_anom.append({"item": item, "vn": vn, "q": q, "prev": prev, "a": a})
            else:
                if abs(q - (prev + a)) > 0.0001:
                    breaks.append({"item": item, "wh": wh, "date": str(r["posting_date"]),
                                   "vt": vt, "vn": vn, "q": q, "prev": prev, "a": a})
                if vt == "Stock Entry":
                    p = (se_info.get(vn) or {}).get("purpose")
                    if p == "Manufacture":
                        if a > 0:
                            buckets["prod"] += a
                            prod_rows.append({"item": item, "wh": wh, "date": str(r["posting_date"]),
                                              "vn": vn, "wo": (se_info.get(vn) or {}).get("work_order") or "",
                                              "set": (se_info.get(vn) or {}).get("stock_entry_type") or "",
                                              "qty": a, "uom": uom})
                        else:
                            buckets["cons"] += a
                    elif p == "Material Issue":
                        buckets["mi"] += a
                    elif p == "Material Transfer":
                        buckets["mt_in" if a > 0 else "mt_out"] += a
                    elif p == "Material Receipt":
                        buckets["mr"] += a
                    elif p == "Repack":
                        buckets["rp_in" if a > 0 else "rp_out"] += a
                    elif p == "Material Consumption for Manufacture":
                        buckets["mcm"] += a
                    else:
                        buckets["oth_in" if a > 0 else "oth_out"] += a
                elif vt == "Delivery Note":
                    buckets["sales_ret" if a > 0 else "dn_out"] += a
                elif vt == "Purchase Receipt":
                    buckets["pr_in" if a > 0 else "pr_out"] += a
                elif vt == "Purchase Invoice":
                    buckets["pi_in" if a > 0 else "pi_out"] += a
                else:
                    buckets["oth_in" if a > 0 else "oth_out"] += a
            if q < -0.0001 and first_neg is None:
                first_neg = {"date": str(r["posting_date"]), "vn": vn, "vt": vt, "q": q}
            min_qat = q if min_qat is None else min(min_qat, q)
            prev = last_qat = q

        bq = bins.get((item, wh), 0.0)
        total = sum(buckets.values())
        computed = begin + total
        if abs(sum_act_all - bq) > 0.0001:
            tot_sum_act_mismatch += 1
        include = (abs(begin) > 0.0001) or (abs(total) > 0.0001) or (abs(bq) > 0.0001)
        if include:
            combos.append({
                "item": item, "iname": iname, "group": group, "uom": uom, "wh": wh,
                "begin": begin, "begin_dt": begin_dt, "buckets": dict(buckets),
                "computed": computed, "actual": bq, "diff": bq - computed,
                "last_qat": last_qat, "n_rows": len(ch),
                "first_neg": first_neg, "min_qat": min_qat,
                "sum_act": sum_act_all,
            })
        if first_neg and min_qat is not None and min_qat < -0.0001:
            neg_rows.append({"item": item, "iname": iname, "wh": wh, "uom": uom,
                             "date": first_neg["date"], "vn": first_neg["vn"], "vt": first_neg["vt"],
                             "min_qat": min_qat, "bin": bq})

    print("| KOMBINASYON_RAPOR |", len(combos))
    d = [c for c in combos if abs(c["diff"]) > 0.01]
    bl = [c for c in combos if abs(c["actual"] - c["last_qat"]) > 0.01]
    print("| FARKLI_KOMBO |", len(d), "| BIN!=SON_QAT |", len(bl))
    print("| KIRIK_HAREKET |", len(breaks), "| RECO_ANOMALI |", len(reco_anom))
    print("| SUM_ACT_MISMATCH (eski yöntemin yanlış işaretleyeceği) |", tot_sum_act_mismatch)

    # SB karşılaştırma
    from erpnext.stock.report.stock_balance.stock_balance import execute as sb
    comp = frappe.db.get_value("Company", {}, "name")
    cols, data = sb(frappe._dict({"company": comp, "from_date": BAS, "to_date": T}))
    sbm = {}
    for r in data:
        sbm[(r.get("item_code"), r.get("warehouse"))] = {
            "open": F(r.get("opening_qty")), "bal": F(r.get("bal_qty")),
            "in": F(r.get("in_qty")), "out": F(r.get("out_qty"))}
    print("| SB_SATIR |", len(sbm))

    keys = {c["item"] + "||" + c["wh"] for c in combos}
    keys_sb = {k[0] + "||" + k[1] for k in sbm}
    allk = keys | keys_sb
    cm_open, cm_bal, miss_open, miss_bal = [], [], [], []
    for k in sorted(allk):
        it, wh = k.split("||")
        c = next((x for x in combos if x["item"] == it and x["wh"] == wh), None)
        s = sbm.get((it, wh))
        begin = c["begin"] if c else 0.0
        bal = c["actual"] if c else 0.0
        if s is None:
            if abs(begin) > 0.01:
                miss_open.append((it, wh, begin))
            if abs(bal) > 0.01:
                miss_bal.append((it, wh, bal))
        else:
            if abs(s["open"] - begin) > 0.01:
                cm_open.append((it, wh, begin, s["open"]))
            if abs(s["bal"] - bal) > 0.01:
                cm_bal.append((it, wh, bal, s["bal"]))
    print("| SB_OPEN_FARK |", len(cm_open), "| SB_OPEN_EKSIK |", len(miss_open))
    print("| SB_BAL_FARK |", len(cm_bal), "| SB_BAL_EKSIK |", len(miss_bal))
    for x in cm_open[:15]:
        print("|   OPEN_FARK |", x)
    for x in cm_bal[:15]:
        print("|   BAL_FARK |", x)

    # Toplamlar
    import collections
    g = lambda k: sum(c["buckets"].get(k, 0) for c in combos)
    print("| TOPLAM_BEGIN |", f"{sum(c['begin'] for c in combos):,.2f}")
    print("| TOPLAM_PROD |", f"{g('prod'):,.2f}", "| CONS |", f"{g('cons'):,.2f}")
    print("| TOPLAM_DN_OUT |", f"{g('dn_out'):,.2f}", "| SALES_RET |", f"{g('sales_ret'):,.2f}")
    print("| TOPLAM_PR |", f"{g('pr_in') + g('pr_out'):,.2f}", "| PI |", f"{g('pi_in') + g('pi_out'):,.2f}",
          "| MR |", f"{g('mr'):,.2f}", "| MI |", f"{g('mi'):,.2f}")
    print("| TOPLAM_MT_NET |", f"{g('mt_in') + g('mt_out'):,.2f}", "| RP |", f"{g('rp_in') + g('rp_out'):,.2f}",
          "| MCM |", f"{g('mcm'):,.2f}")
    print("| TOPLAM_RECO_QAT |", f"{g('reco'):,.2f}", "| RECO_ACT |", f"{sum(r['act'] for r in reco_rows):,.2f}")
    print("| TOPLAM_COMPUTED |", f"{sum(c['computed'] for c in combos):,.2f}", "| ACTUAL |", f"{sum(c['actual'] for c in combos):,.2f}")

    # HM SU kontrol
    hs = [r for r in reco_rows if r["item"] == "HM SU"]
    print("| HM_SU_RECO |", hs)

    # Üretim özet
    print("| URETIM_SATIR |", len(prod_rows), "| URETIM_WO_DOLU |", sum(1 for r in prod_rows if r["wo"]))
    pu = collections.Counter((r["item"], r["uom"]) for r in prod_rows)
    print("| URETIM_KALEM |", len(pu))
    for (i2, u), n in pu.most_common(12):
        print("|   URT |", i2, "|", u, "|", n, "fiş")

    # Negatif
    print("| NEGATIF |", len(neg_rows))
    for x in neg_rows[:25]:
        print("|   NEG |", x["item"], "|", x["wh"], "|", x["date"], "|", x["vn"], "| min", f"{x['min_qat']:,.2f}", "| bin", f"{x['bin']:,.2f}")

    # SI vs DN
    si = frappe.db.sql(
        """
        SELECT sii.item_code, SUM(sii.qty) q, COUNT(*) n
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name = sii.parent
        WHERE si.docstatus = 1 AND si.posting_date >= %s AND si.posting_date <= %s
        GROUP BY sii.item_code
        """, (BAS, T), as_dict=True)
    si_map = {x["item_code"]: F(x["q"]) for x in si}
    dn_map = defaultdict(float)
    for c in combos:
        dn_map[c["item"]] += c["buckets"].get("dn_out", 0) + c["buckets"].get("sales_ret", 0)
    tot_si, tot_dn = sum(si_map.values()), sum(dn_map.values())
    print("| SI_KALEM |", len(si_map), "| SI_MIKTAR(KDV'siz karma) |", f"{tot_si:,.2f}")
    print("| DN_NET_KARMA |", f"{tot_dn:,.2f}")

    json.dump({"ts": ts, "T": T, "BAS": BAS, "combos": combos, "reco": reco_rows,
               "prod": prod_rows, "neg": neg_rows, "breaks": breaks, "reco_anom": reco_anom,
               "sb": {k[0] + "||" + k[1]: v for k, v in sbm.items()},
               "sb_cmp": {"open": cm_open, "bal": cm_bal, "miss_open": miss_open, "miss_bal": miss_bal},
               "stats": {"combos": len(combos), "diff": len(d), "bin_last": len(bl),
                         "breaks": len(breaks), "sum_act_mismatch": tot_sum_act_mismatch,
                         "neg": len(neg_rows), "prod_rows": len(prod_rows),
                         "si_map": si_map, "dn_map": dict(dn_map),
                         "totals": {"begin": sum(c['begin'] for c in combos),
                                    "computed": sum(c['computed'] for c in combos),
                                    "actual": sum(c['actual'] for c in combos),
                                    "prod": g('prod'), "cons": g('cons'), "dn_out": g('dn_out'),
                                    "sales_ret": g('sales_ret'), "reco_qat": g('reco'),
                                    "reco_act": sum(r['act'] for r in reco_rows)},
                         "sb_rows": len(sbm), "future": fut, "canc": canc}},
              open(J, "w"), ensure_ascii=False, default=str, indent=1)
    print("| JSON |", J)
    return {}