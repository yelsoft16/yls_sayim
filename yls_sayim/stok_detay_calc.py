# -*- coding: utf-8 -*-
"""Detaylı Stok Miktar ve Maliyet Raporu — HESAPLAMA. Salt okunur."""
import json
from collections import defaultdict

import frappe

J = "/tmp/stok_detay.json"
EPS = 0.0001

FOUR = [
    ("MAMÜL", "MAMUL"),
    ("YARI MAMÜL", "YARI MAMUL"),
    ("YARDIMCI MALZEME", "YARDIMCI HAMMADDE"),
    ("AMBALAJ", "AMBALAJ"),
]
OTHER = ["HAMMADDE", "Raw Material", "Consumable", "Giderler", "Products", "YÖNETİM MASRAFI", "Services"]


def execute():
    from frappe.utils import now, today
    ts = str(now())
    print("| NOW |", ts, "| TODAY |", today())

    comp = frappe.db.sql("SELECT name, default_currency FROM `tabCompany` LIMIT 1", as_dict=True)
    print("| COMPANY |", comp[0]["name"], "| CUR |", comp[0]["default_currency"])

    whs = [r["name"] for r in frappe.db.sql("SELECT name FROM `tabWarehouse` WHERE is_group=0", as_dict=True)]
    whset = set(whs)
    print("| PHYSICAL_WH |", len(whs))

    bins = frappe.db.sql("SELECT item_code, warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin`", as_dict=True)
    bins_phys = [b for b in bins if b["warehouse"] in whset]
    print("| BIN_ALL |", len(bins), "| BIN_PHYS |", len(bins_phys))

    items = frappe.db.sql("SELECT name, item_name, item_group, stock_uom, disabled, is_stock_item FROM `tabItem`", as_dict=True)

    per = defaultdict(list)
    for b in bins_phys:
        per[b["item_code"]].append(b)

    rows = []
    for it in items:
        bl = per.get(it["name"], [])
        qty = sum(float(x["actual_qty"] or 0) for x in bl)
        val = sum(float(x["stock_value"] or 0) for x in bl)
        whl = [(x["warehouse"], float(x["actual_qty"] or 0), float(x["stock_value"] or 0))
               for x in bl if abs(float(x["actual_qty"] or 0)) > EPS or abs(float(x["stock_value"] or 0)) > 0.01]
        whl.sort(key=lambda x: -abs(x[1]))
        rate = (val / qty) if abs(qty) > EPS else None
        rows.append({
            "code": it["name"], "name": (it["item_name"] or "").strip(), "group": it["item_group"],
            "uom": (it["stock_uom"] or "").strip(), "disabled": int(it["disabled"] or 0),
            "is_stock": int(it["is_stock_item"]) if it["is_stock_item"] is not None else 1,
            "qty": qty, "val": val, "rate": rate, "whs": whl, "nb": len(bl),
        })

    # --- 4 grup istatistikleri ---
    res = {"ts": ts, "today": str(today()), "company": comp[0]["name"], "cur": comp[0]["default_currency"],
           "groups": {}, "other_groups": {}, "checks": {}, "lists": {}, "main": [], "zero": []}

    for erp_g, tr_g in FOUR:
        gl = [r for r in rows if r["group"] == erp_g]
        pos = [r for r in gl if r["qty"] > EPS]
        neg = [r for r in gl if r["qty"] < -EPS]
        zero = [r for r in gl if abs(r["qty"]) <= EPS]
        tv = sum(r["val"] for r in gl)
        # main sheet: qty!=0 or val!=0
        main_g = [r for r in gl if abs(r["qty"]) > EPS or abs(r["val"]) > 0.01]
        zero_g = [r for r in gl if abs(r["qty"]) <= EPS and abs(r["val"]) <= 0.01]
        for r in main_g:
            r2 = dict(r); r2["ana"] = tr_g; r2["alt"] = erp_g
            res["main"].append(r2)
        for r in zero_g:
            r2 = dict(r); r2["ana"] = tr_g; r2["alt"] = erp_g
            res["zero"].append(r2)
        res["groups"][tr_g] = {
            "erp": erp_g, "n_total": len(gl), "n_pos": len(pos), "n_neg": len(neg), "n_zero": len(zero),
            "total_value": tv, "n_main": len(main_g),
            "n_nonstock": sum(1 for r in gl if r["is_stock"] == 0),
            "val_pos": sum(r["val"] for r in pos + neg),
        }
        print(f"| GROUP | {tr_g} ({erp_g}) | çeşit={len(gl)} | poz={len(pos)} | sıfır={len(zero)} | neg={len(neg)} | değer={tv:,.2f} | main={len(main_g)} | nonstock={res['groups'][tr_g]['n_nonstock']}")
        # sıralama kontrolü: poz+sıfır+neg == total
        if len(pos) + len(zero) + len(neg) != len(gl):
            print(f"| !! SAYIM UYUMSUZ | {tr_g}")

    # --- Kapsam dışı gruplar ---
    for g in OTHER:
        gl = [r for r in rows if r["group"] == g]
        act = [r for r in gl if abs(r["qty"]) > EPS or abs(r["val"]) > 0.01]
        tv = sum(r["val"] for r in gl)
        res["other_groups"][g] = {"n_total": len(gl), "n_act": len(act), "total_value": tv,
                                  "items": [{"code": r["code"], "name": r["name"], "uom": r["uom"], "qty": r["qty"], "val": r["val"]} for r in act]}
        if act:
            print(f"| OTHER | {g} | çeşit={len(gl)} | stoklu={len(act)} | değer={tv:,.2f}")

    # --- Kontroller ---
    # 1) SQL toplam doğrulaması (4 grup)
    gs = [g for g, _ in FOUR]
    sql_tot = frappe.db.sql(
        """
        SELECT SUM(b.stock_value) v FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code
        JOIN `tabWarehouse` w ON w.name=b.warehouse
        WHERE i.item_group IN %(gs)s AND w.is_group=0
        """, {"gs": gs}, as_dict=True)[0]["v"]
    rep_tot = sum(res["groups"][tr]["total_value"] for _, tr in FOUR)
    res["checks"]["sql_total"] = float(sql_tot or 0)
    res["checks"]["report_total"] = rep_tot
    res["checks"]["total_diff"] = float(sql_tot or 0) - rep_tot
    print(f"| CHECK_TOTAL | SQL={float(sql_tot or 0):,.2f} | RAPOR={rep_tot:,.2f} | FARK={float(sql_tot or 0)-rep_tot:,.2f}")

    # 2) Bin içi tutarlılık: qty*rate vs stock_value (fiziksel depo)
    mism = []
    for b in bins_phys:
        q = float(b["actual_qty"] or 0); v = float(b["stock_value"] or 0); rr = float(b["valuation_rate"] or 0)
        if abs(q * rr - v) > 0.011:
            mism.append({"item": b["item_code"], "wh": b["warehouse"], "q": q, "rate": rr, "val": v, "diff": q * rr - v})
    res["checks"]["bin_rate_mismatch"] = len(mism)
    res["checks"]["bin_rate_mismatch_list"] = mism[:50]
    print(f"| CHECK_BIN_RATE | uyumsuz={len(mism)}")
    for x in mism[:12]:
        print("|   BINMIS |", x["item"], "|", x["wh"][:24], "| q=", x["q"], "| rate=", x["rate"], "| val=", x["val"], "| fark=", round(x["diff"], 4))

    # 3) İleri tarihli SLE
    fut = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1 AND posting_date > %s", (str(today()),), as_dict=True)[0]["c"]
    res["checks"]["future_sle"] = fut
    print("| CHECK_FUTURE_SLE |", fut)

    # 4) Mükerrer kod kontrolü
    codes = [r["code"] for r in res["main"]] + [r["code"] for r in res["zero"]]
    dup = len(codes) - len(set(codes))
    res["checks"]["dup"] = dup
    print("| CHECK_DUP |", dup)

    # --- Kontrol listeleri (4 grup) ---
    four_rows = [r for r in rows if r["group"] in gs]
    lists = {
        "negatives": [r for r in four_rows if r["qty"] < -EPS],
        "no_cost": [r for r in four_rows if r["qty"] > EPS and abs(r["val"]) < 0.01],
        "anomaly_value": [r for r in four_rows if abs(r["qty"]) <= EPS and abs(r["val"]) > 0.01],
        "passive_stock": [r for r in four_rows if r["disabled"] == 1 and (abs(r["qty"]) > EPS or abs(r["val"]) > 0.01)],
        "neg_value": [r for r in four_rows if r["qty"] > EPS and r["val"] < -0.01],
    }
    for k, v in lists.items():
        res["lists"][k] = [{"code": r["code"], "name": r["name"], "group": r["group"], "uom": r["uom"],
                            "qty": r["qty"], "val": r["val"], "whs": r["whs"], "disabled": r["disabled"]} for r in v]
        print(f"| LIST | {k} | {len(v)}")
        for r in v[:8]:
            print(f"|   {k} | {r['code']} | {r['name'][:36]} | q={r['qty']:.4f} | v={r['val']:.2f}")

    # Top kalemler (4 grup, değere göre)
    top = sorted([r for r in four_rows if r["val"] > 0.01], key=lambda x: -x["val"])[:25]
    res["top"] = [{"code": r["code"], "name": r["name"], "group": r["group"], "uom": r["uom"], "qty": r["qty"], "val": r["val"], "rate": r["rate"]} for r in top]
    for r in top[:12]:
        print(f"| TOP | {r['code']} | {r['name'][:38]} | {r['group']} | {r['qty']:,.2f} {r['uom']} | rate={r['rate']:,.4f} | {r['val']:,.2f}")

    json.dump(res, open(J, "w"), ensure_ascii=False, default=str, indent=1)
    print("| JSON |", J)
    return {}