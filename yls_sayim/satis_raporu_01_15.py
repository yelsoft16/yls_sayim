import json

import frappe

OUT = "/tmp/satis_raporu_veri.json"


def execute():
    rows = frappe.db.sql(
        """
        SELECT si.customer, si.customer_name, si.name AS fatura, si.posting_date, si.is_return,
               sii.item_code, sii.item_name, sii.qty, sii.stock_uom,
               sii.base_net_amount, sii.base_amount, sii.base_rate
        FROM `tabSales Invoice Item` sii
        INNER JOIN `tabSales Invoice` si ON si.name = sii.parent
        WHERE si.docstatus = 1
          AND si.posting_date >= '2026-07-01' AND si.posting_date <= '2026-09-15'
        ORDER BY si.customer, si.posting_date, si.name
        """,
        as_dict=True,
    )
    print(f"## SATIŞ FATURA SATIRLARI (01.07.2026 - 15.09.2026): {len(rows)}")

    agg = {}
    for r in rows:
        c = (r["customer"], r["customer_name"])
        k = (r["item_code"], r["item_name"], r["stock_uom"])
        a = agg.setdefault(c, {}).setdefault(k, {"qty": 0.0, "tutar": 0.0, "fatura": set()})
        a["qty"] += float(r["qty"] or 0)
        a["tutar"] += float(r["base_net_amount"] or 0)
        a["fatura"].add(r["fatura"])

    veri = []
    genel = 0.0
    for (cust, cname), urunler in sorted(agg.items(), key=lambda x: -sum(v["tutar"] for v in x[1].values())):
        toplam = sum(v["tutar"] for v in urunler.values())
        genel += toplam
        veri.append({
            "customer": cust,
            "customer_name": cname,
            "toplam": round(toplam, 2),
            "urunler": [
                {"kod": k[0], "ad": k[1], "birim": k[2], "miktar": round(v["qty"], 2),
                 "tutar": round(v["tutar"], 2), "fatura": len(v["fatura"])}
                for k, v in sorted(urunler.items(), key=lambda x: -x[1]["tutar"])
            ],
        })
    json.dump({"musteriler": veri, "genel_toplam": round(genel, 2), "satir": len(rows)}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"MÜŞTERİ SAYISI: {len(veri)} | GENEL TOPLAM (KDV hariç): {genel:,.2f} TL")
    for v in veri[:100]:
        print(f"| {v['customer_name']} | {len(v['urunler'])} ürün | {v['toplam']:,.2f} |")
    return {"musteri": len(veri), "satir": len(rows), "genel": round(genel, 2)}