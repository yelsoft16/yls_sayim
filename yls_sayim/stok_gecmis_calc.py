# -*- coding: utf-8 -*-
"""Geçmişe yönelik stok adetleri — ay sonu bakiyeleri (qat yöntemi). Salt okunur."""
import json
from collections import defaultdict

import frappe

J = "/tmp/stok_gecmis.json"


def execute():
    from frappe.utils import now, today
    T = str(today())
    ts = str(now())
    print("| NOW |", ts, "| TODAY |", T)

    whset = {r["name"] for r in frappe.db.sql("SELECT name FROM `tabWarehouse` WHERE is_group=0", as_dict=True)}

    rows = frappe.db.sql(
        """
        SELECT item_code, warehouse, posting_date, qty_after_transaction
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND docstatus = 1
        ORDER BY item_code, warehouse, posting_date, posting_time, creation
        """, as_dict=True)
    rows = [r for r in rows if r["warehouse"] in whset]
    print("| SLE_AKTIF_FIZIKSEL |", len(rows))

    cutoffs = ["2026-05-31", "2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30", T]

    combos = defaultdict(list)
    for r in rows:
        combos[(r["item_code"], r["warehouse"])].append(r)
    print("| KOMBO |", len(combos))

    combo_bal = {}
    for key, lst in combos.items():
        idx = 0
        cur = 0.0
        bals = []
        for c in cutoffs:
            while idx < len(lst) and str(lst[idx]["posting_date"]) <= c:
                cur = float(lst[idx]["qty_after_transaction"] or 0)
                idx += 1
            bals.append(cur)
        combo_bal[key] = bals

    items = {r["name"]: r for r in frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem`", as_dict=True)}

    item_bal = defaultdict(lambda: [0.0] * len(cutoffs))
    for (it, wh), bals in combo_bal.items():
        ib = item_bal[it]
        for i, b in enumerate(bals):
            ib[i] += b

    # Validasyon: bugünkü kolon = Bin
    bins = {(r["item_code"], r["warehouse"]): float(r["actual_qty"] or 0)
            for r in frappe.db.sql("SELECT item_code, warehouse, actual_qty FROM `tabBin`", as_dict=True)}
    mism = []
    for key, bals in combo_bal.items():
        b = bins.get(key, 0.0)
        if abs(b - bals[-1]) > 0.011:
            mism.append({"key": list(key), "bin": b, "calc": bals[-1]})
    only_bin = [(list(k), v) for k, v in bins.items() if k not in combo_bal and abs(v) > 0.011]
    print("| VALIDASYON_MISMATCH |", len(mism), "| BIN_ONLY |", len(only_bin))
    for m in mism[:10]:
        print("|   MIS |", m)
    for m in only_bin[:10]:
        print("|   BINONLY |", m)

    res = {"ts": ts, "T": T, "cutoffs": cutoffs, "items": [], "combos": [],
           "mism": mism, "only_bin": only_bin}

    for it, bals in sorted(item_bal.items()):
        info = items.get(it, {})
        res["items"].append({
            "code": it, "name": (info.get("item_name") or "").strip(),
            "group": info.get("item_group") or "", "uom": (info.get("stock_uom") or "").strip(),
            "disabled": int(info.get("disabled") or 0), "bals": [round(b, 4) for b in bals]})

    nz_combo = 0
    for (it, wh), bals in sorted(combo_bal.items()):
        if all(abs(b) <= 0.0001 for b in bals):
            continue
        nz_combo += 1
        info = items.get(it, {})
        res["combos"].append({
            "code": it, "wh": wh, "group": info.get("item_group") or "",
            "uom": (info.get("stock_uom") or "").strip(),
            "bals": [round(b, 4) for b in bals]})
    print("| KOMBO_NONZERO |", nz_combo, "/", len(combo_bal))

    print()
    res["cut_summary"] = []
    for i, c in enumerate(cutoffs):
        nz = 0
        per_uom = defaultdict(float)
        for it, bals in item_bal.items():
            if abs(bals[i]) > 0.0001:
                nz += 1
                per_uom[items.get(it, {}).get("stock_uom") or "?"] += bals[i]
        s = " | ".join(f"{u}={v:,.2f}" for u, v in sorted(per_uom.items(), key=lambda x: -abs(x[1])))
        print(f"| CUT | {c} | stoklu ürün={nz} | {s}")
        res["cut_summary"].append({"cutoff": c, "n": nz, "uoms": dict(per_uom)})

    print()
    for code in ("MMV 0004", "HMDV 0001", "HMDV 0002", "MMV 0001-1", "MMV 0007", "MMV 0002", "MMŞ 0001", "MMA 0001"):
        b = item_bal.get(code)
        if b is None:
            print("| V |", code, "| kayıt yok")
            continue
        lbl = " ".join(f"{c[8:10]}.{c[5:7]}={x:,.2f}" for c, x in zip(cutoffs, b))
        print("| V |", code, "|", (items.get(code, {}).get("item_name") or "")[:36], "|", lbl)

    json.dump(res, open(J, "w"), ensure_ascii=False, default=str, indent=1)
    print("| JSON |", J, "| items:", len(res["items"]), "| combos:", len(res["combos"]))
    return {}