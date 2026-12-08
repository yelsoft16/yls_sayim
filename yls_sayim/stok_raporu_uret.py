import json
from datetime import datetime, timedelta, timezone

import frappe

OUT_JSON = "/tmp/stok_detay.json"


def num(v):
    return float(v or 0)


def execute():
    tr = datetime.now(timezone.utc) + timedelta(hours=3)
    zaman = tr.strftime("%d.%m.%Y %H:%M")

    rows = frappe.db.sql(
        """
        SELECT b.warehouse, b.item_code, i.item_name, i.item_group, i.stock_uom, i.disabled AS item_disabled,
               b.actual_qty, b.valuation_rate, b.stock_value, b.projected_qty,
               w.disabled AS wh_disabled, w.is_group, w.parent_warehouse
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        INNER JOIN `tabWarehouse` w ON w.name = b.warehouse
        WHERE (b.actual_qty != 0 OR b.stock_value != 0)
          AND w.is_group = 0
        ORDER BY b.warehouse, b.stock_value DESC
        """,
        as_dict=True,
    )
    print(f"## SATIR SAYISI: {len(rows)} | Zaman: {zaman}")

    detay = []
    for r in rows:
        qty = num(r["actual_qty"])
        vr = num(r["valuation_rate"])
        sv = num(r["stock_value"])
        bekl = qty * vr
        notlar = []
        if qty < 0 or sv < 0:
            notlar.append("Negatif bakiye — kontrol gerekli")
        if abs(qty) < 0.0001 and abs(sv) > 0.0001:
            notlar.append("Miktar sıfır, stok değeri var — kontrol gerekli")
        if abs(sv) < 0.0001 and abs(qty) > 0.0001:
            notlar.append("Sıfır stok değeri — kontrol gerekli")
        if abs(qty) > 0.0001 and abs(bekl - sv) > 0.01:
            notlar.append(f"Miktar×birim ({bekl:,.2f}) ≠ kayıtlı değer ({sv:,.2f}) — yuvarlama/fark kontrolü")
        if r["item_disabled"]:
            notlar.append("Pasif ürün")
        if r["wh_disabled"]:
            notlar.append("Pasif depo")
        detay.append({
            "depo": r["warehouse"], "kod": r["item_code"], "ad": r["item_name"], "grup": r["item_group"],
            "miktar": qty, "birim": r["stock_uom"], "birim_maliyet": vr, "tutar": sv,
            "not": "; ".join(notlar),
        })

    json.dump({"zaman": zaman, "satirlar": detay}, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False)

    # Depo toplamları
    depo_top = {}
    for d in detay:
        depo_top[d["depo"]] = depo_top.get(d["depo"], 0.0) + d["tutar"]
    print(f"\n## DEPO TOPLAMLARI ({len(depo_top)} depo)")
    for w, t in sorted(depo_top.items(), key=lambda x: -x[1]):
        print(f"| {w} | {t:,.2f} |")
    print(f"| **GENEL TOPLAM** | **{sum(depo_top.values()):,.2f}** |")

    # Grup toplamları
    grup_top = {}
    for d in detay:
        grup_top[d["grup"]] = grup_top.get(d["grup"], 0.0) + d["tutar"]
    print(f"\n## ÜRÜN GRUBU TOPLAMLARI")
    for g, t in sorted(grup_top.items(), key=lambda x: -x[1]):
        print(f"| {g} | {t:,.2f} |")

    # Birim bazında miktar toplamları
    birim_top = {}
    for d in detay:
        b = birim_top.setdefault(d["birim"], {"miktar": 0.0, "tutar": 0.0, "satir": 0})
        b["miktar"] += d["miktar"]
        b["tutar"] += d["tutar"]
        b["satir"] += 1
    print(f"\n## BİRİM BAZINDA TOPLAMLAR")
    for u, b in sorted(birim_top.items()):
        print(f"| {u} | satır={b['satir']} | miktar={b['miktar']:,.2f} | tutar={b['tutar']:,.2f} |")

    # Ürün özeti
    urun = {}
    for d in detay:
        u = urun.setdefault((d["kod"], d["ad"], d["birim"]), {"miktar": 0.0, "tutar": 0.0})
        u["miktar"] += d["miktar"]
        u["tutar"] += d["tutar"]
    print(f"\n## ÜRÜN SAYISI: {len(urun)}")
    ust = sorted(urun.items(), key=lambda x: -x[1]["tutar"])[:40]
    for (k, a, b), v in ust:
        print(f"| {k} - {a} | {v['miktar']:,.2f} {b} | {v['tutar']:,.2f} |")

    # İşaretli satırlar
    isaretli = [d for d in detay if d["not"]]
    print(f"\n## İŞARETLİ SATIRLAR: {len(isaretli)}")
    for d in isaretli:
        print(f"| {d['depo']} | {d['kod']} - {d['ad']} | {d['miktar']:,.2f} {d['birim']} | {d['tutar']:,.2f} | {d['not']} |")
    return {"satir": len(detay)}