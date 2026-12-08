# -*- coding: utf-8 -*-
"""Genel gider hesaplaması v2 — önek eşleşmeli. Salt okunur."""
import json
from collections import defaultdict
from datetime import date

import frappe

J = "/tmp/genel_gider.json"

GY = ["770.01.0002", "770.01.0003", "770.01.0004", "770.01.0007", "770.01.0008", "770.01.0010",
      "770.01.0011", "770.01.0012", "770.01.0016", "770.01.0018", "770.01.0022", "770.01.0023",
      "770.01.0025", "770.01.0026", "770.01.0027", "770.04.0001", "770.07.0001",
      "770.08.0003", "770.08.0004", "770.95.0010"]
SABIT = ["730.01.0002", "730.01.0003", "730.02.0003", "730.02.0005", "730.02.0012", "730.06.0001", "730.03.0010"]
PAZ = ["760.01.0002", "760.01.0005", "760.01.0007"]
KONTROL = ["730.01.0001", "730.01.0004", "730.01.0005", "730.03.0005"]
DEGISKEN = ["730.02.0001", "730.02.0002"]
SATIS_DEG = ["760.01.0001"]
ITHALAT = ["760.03.0001", "760.03.0002"]
OLAGANDISI = ["770.01.0017"]
VERGI = ["770.95.0015"]
COGS = ["620.01.0001", "621.01.0001", "621.01.0002", "621.01.0003", "621.02.0001", "621.02.0002", "710.01.0001", "940.99"]


def _conds(codes):
    return " OR ".join(f"a.name LIKE '{c}%'" for c in codes)


def execute():
    from frappe.utils import today
    T = str(today())

    def q(codes):
        if not codes:
            return {}
        rows = frappe.db.sql(
            f"""
            SELECT a.name, a.account_name,
                   IFNULL(SUM(g.debit),0)-IFNULL(SUM(g.credit),0) net
            FROM `tabAccount` a
            JOIN `tabGL Entry` g ON g.account=a.name
            WHERE ({_conds(codes)}) AND g.posting_date BETWEEN '2026-01-01' AND '{T}'
              AND g.is_cancelled=0 AND g.docstatus=1
            GROUP BY a.name, a.account_name ORDER BY net DESC
            """, as_dict=True)
        out = {}
        for r in rows:
            for c in codes:
                if r["name"].startswith(c):
                    out[c] = {"full": r["name"], "name": r["account_name"], "net": float(r["net"])}
                    break
        return out

    gy = q(GY); sb = q(SABIT); pz = q(PAZ)
    ko = q(KONTROL); dg = q(DEGISKEN); sd = q(SATIS_DEG); it = q(ITHALAT)
    ol = q(OLAGANDISI); vg = q(VERGI); cg = q(COGS)

    tgy = sum(v["net"] for v in gy.values())
    tsb = sum(v["net"] for v in sb.values())
    tpz = sum(v["net"] for v in pz.values())
    tko = sum(v["net"] for v in ko.values())
    tdg = sum(v["net"] for v in dg.values())
    tsd = sum(v["net"] for v in sd.values())
    tit = sum(v["net"] for v in it.values())
    tol = sum(v["net"] for v in ol.values())
    tvg = sum(v["net"] for v in vg.values())
    tcg = sum(v["net"] for v in cg.values())
    toplam = tgy + tsb + tpz

    takvim = (date.fromisoformat(T) - date(2026, 1, 1)).days + 1
    calisma = int(frappe.db.sql(
        "SELECT COUNT(DISTINCT posting_date) n FROM `tabStock Entry` WHERE docstatus=1 AND purpose='Manufacture' AND posting_date BETWEEN '2026-01-01' AND %s",
        (T,), as_dict=True)[0]["n"])

    print("| TARİH |", T, "| takvim:", takvim, "| üretim günü:", calisma)
    print("| GY |", f"{tgy:,.2f}", "| SABİT |", f"{tsb:,.2f}", "| PAZ |", f"{tpz:,.2f}", "| TOPLAM |", f"{toplam:,.2f}")
    print("| KONTROL |", f"{tko:,.2f}", "| DEĞİŞKEN |", f"{tdg:,.2f}", "| SATIŞ NAKLİYE |", f"{tsd:,.2f}",
          "| İTHALAT |", f"{tit:,.2f}", "| OLAĞANDIŞI |", f"{tol:,.2f}", "| VERGİ |", f"{tvg:,.2f}", "| COGS |", f"{tcg:,.2f}")
    print("| TAKVİM GÜNLÜK |", f"{toplam / takvim:,.2f}", "| ÇALIŞMA GÜNLÜK |", f"{toplam / calisma:,.2f}")
    print()
    print("### GY DETAY")
    for k in GY:
        if k in gy:
            print(f"| {k} | {gy[k]['name']} | {gy[k]['net']:,.2f}")
    print("### SABİT DETAY")
    for k in SABIT:
        if k in sb:
            print(f"| {k} | {sb[k]['name']} | {sb[k]['net']:,.2f}")
    print("### PAZ DETAY")
    for k in PAZ:
        if k in pz:
            print(f"| {k} | {pz[k]['name']} | {pz[k]['net']:,.2f}")

    # aylık
    tum = GY + SABIT + PAZ
    aylik = frappe.db.sql(
        f"""
        SELECT DATE_FORMAT(g.posting_date, '%Y-%m') ay, g.account, SUM(g.debit)-SUM(g.credit) net
        FROM `tabGL Entry` g JOIN `tabAccount` a ON a.name=g.account
        WHERE ({_conds(tum)}) AND g.posting_date BETWEEN '2026-01-01' AND '{T}'
          AND g.is_cancelled=0 AND g.docstatus=1
        GROUP BY ay, g.account ORDER BY ay
        """, as_dict=True)
    ayd = defaultdict(lambda: {"gy": 0.0, "sb": 0.0, "pz": 0.0})
    for r in aylik:
        a = r["account"]
        for c in GY:
            if a.startswith(c):
                ayd[r["ay"]]["gy"] += float(r["net"] or 0); break
        else:
            for c in SABIT:
                if a.startswith(c):
                    ayd[r["ay"]]["sb"] += float(r["net"] or 0); break
            else:
                ayd[r["ay"]]["pz"] += float(r["net"] or 0)

    pgm = {r["ay"]: int(r["n"]) for r in frappe.db.sql(
        "SELECT DATE_FORMAT(posting_date, '%%Y-%%m') ay, COUNT(DISTINCT posting_date) n FROM `tabStock Entry` WHERE docstatus=1 AND purpose='Manufacture' AND posting_date BETWEEN '2026-01-01' AND %s GROUP BY ay",
        (T,), as_dict=True)}

    print()
    print("### AYLIK")
    for ay in sorted(ayd):
        v = ayd[ay]
        tot = v["gy"] + v["sb"] + v["pz"]
        n = pgm.get(ay, 0)
        print("|", ay, "| GY:", f"{v['gy']:,.2f}", "| SB:", f"{v['sb']:,.2f}", "| PZ:", f"{v['pz']:,.2f}",
              "| TOP:", f"{tot:,.2f}", "| üretim günü:", n, "| günlük:", f"{(tot / n if n else 0):,.2f}")

    hepsi = []
    for src, kat in ((gy, "Genel Yönetim"), (sb, "Sabit Üretim"), (pz, "Pazarlama / Satış")):
        for k, v in src.items():
            hepsi.append((k, v["name"], v["net"], kat))
    hepsi.sort(key=lambda x: -x[2])
    print()
    print("### TOP 20")
    for i, (k, ad, t, kat) in enumerate(hepsi[:20], 1):
        print(f"| {i} | {k} | {ad} | {t:,.2f} | {t / toplam * 100:.2f}% | {kat}")

    json.dump({"T": T, "takvim": takvim, "calisma": calisma,
               "gy": gy, "sb": sb, "pz": pz, "ko": ko, "dg": dg, "sd": sd, "it": it, "ol": ol, "vg": vg, "cg": cg,
               "tgy": tgy, "tsb": tsb, "tpz": tpz, "toplam": toplam, "tko": tko, "tdg": tdg, "tsd": tsd,
               "tit": tit, "tol": tol, "tvg": tvg, "tcg": tcg,
               "aylik": {k: v for k, v in ayd.items()}, "pgm": pgm, "top20": hepsi[:20]},
              open(J, "w"), ensure_ascii=False, default=str, indent=1)
    print("| JSON |", J)
    return {}