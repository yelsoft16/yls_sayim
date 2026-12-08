import json

import frappe

J = "/tmp/mut2_calc.json"


def execute():
    d = json.load(open(J))
    combos = d["combos"]

    # 1) SB eksik satırları: kapanış 0 mı / değer 0 mı kontrolü
    print("## SB EKSİK SATIR ANALİZİ")
    for it, wh, begin in d["sb_cmp"]["miss_open"]:
        c = next((x for x in combos if x["item"] == it and x["wh"] == wh), None)
        if not c:
            continue
        val = frappe.db.sql(
            "SELECT stock_value FROM `tabBin` WHERE item_code=%s AND warehouse=%s", (it, wh), as_dict=True)
        sv = float(val[0]["stock_value"]) if val else 0.0
        print(f"| {it} | {wh[:20]} | açılış={begin:,.2f} | kapanış={c['actual']:,.2f} | değer={sv:,.2f} | SB'de yok")

    # 2) Özet istatistikler (rapor için)
    from collections import defaultdict
    n = len(combos)
    farkli = [c for c in combos if abs(c["diff"]) > 0.01]
    print(f"\n## ÖZET: kombi={n} | farklı={len(farkli)} | ürün={len({c['item'] for c in combos})}")
    byg = defaultdict(lambda: {"n": 0, "f": 0})
    for c in combos:
        byg[c["group"] or "(yok)"]["n"] += 1
        if abs(c["diff"]) > 0.01:
            byg[c["group"] or "(yok)"]["f"] += 1
    for g in sorted(byg):
        v = byg[g]
        print(f"| GRUP | {g} | mutabık={v['n']-v['f']} | farklı={v['f']} | toplam={v['n']}")

    # 3) Ürün bazında: birden fazla depolu ürünler
    itm = defaultdict(lambda: {"wh": 0, "f": 0, "diff": 0.0})
    for c in combos:
        itm[c["item"]]["wh"] += 1
        itm[c["item"]]["diff"] += c["diff"]
        if abs(c["diff"]) > 0.01:
            itm[c["item"]]["f"] += 1
    nf = sum(1 for v in itm.values() if v["f"] > 0)
    print(f"| URUN_BAZINDA | ürün={len(itm)} | farklı ürün={nf}")

    # 4) Mamul özet
    mam = [c for c in combos if c["group"] == "MAMÜL"]
    print(f"| MAMUL | kombi={len(mam)} | farklı={sum(1 for c in mam if abs(c['diff'])>0.01)}")
    hm = [c for c in combos if c["group"] == "HAMMADDE"]
    print(f"| HAMMADDE | kombi={len(hm)} | farklı={sum(1 for c in hm if abs(c['diff'])>0.01)}")
    am = [c for c in combos if c["group"] == "AMBALAJ"]
    print(f"| AMBALAJ | kombi={len(am)} | farklı={sum(1 for c in am if abs(c['diff'])>0.01)}")

    # 5) Birim bazlı toplamlar
    by_u = defaultdict(lambda: {"begin": 0, "prod": 0, "dn": 0, "comp": 0, "act": 0, "n": 0})
    for c in combos:
        u = c["uom"] or "(yok)"
        by_u[u]["n"] += 1
        by_u[u]["begin"] += c["begin"]
        by_u[u]["prod"] += c["buckets"].get("prod", 0)
        by_u[u]["dn"] += c["buckets"].get("dn_out", 0)
        by_u[u]["comp"] += c["computed"]
        by_u[u]["act"] += c["actual"]
    print("| BIRIMLER:")
    for u in sorted(by_u):
        v = by_u[u]
        print(f"|   {u} | n={v['n']} | açılış={v['begin']:,.2f} | üretim={v['prod']:,.2f} | dn={v['dn']:,.2f} | kapanış_hesaplanan={v['comp']:,.2f} | gerçek={v['act']:,.2f} | fark={v['act']-v['comp']:,.2f}")

    # 6) Negatif ürün sayısı (benzersiz)
    print(f"| NEGATIF_KOMBI | {len(d['neg'])} | ürün={len({r['item'] for r in d['neg']})}")

    # 7) Üretim toplamı mamul bazında
    tot = defaultdict(float)
    for r in d["prod"]:
        tot[r["item"]] += r["qty"]
    print(f"| URETIM_KALEM_SAYI | {len(tot)}")
    top = sorted(tot.items(), key=lambda kv: -kv[1])[:10]
    for k, v in top:
        print(f"|   TOP | {k} | {v:,.2f}")
    return {}