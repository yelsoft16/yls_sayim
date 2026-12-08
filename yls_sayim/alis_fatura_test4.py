# -*- coding: utf-8 -*-
import frappe


def execute():
    r = frappe.get_doc("Report", "Alış Faturaları Raporu")
    cols, data, msg, chart, summary = r.execute_script(
        {"from_date": "2026-10-01", "to_date": "2026-11-12"})
    print("kolon:", [c["fieldname"] for c in cols])
    print("satır:", len(data))
    for d in data[:4]:
        print(d["posting_date"], d["name"], d["item_code"], "|", d["qty"], d["uom"], "| birim:", d["birim_tutar"], "| net:", d["net_tutar"])
    sifir = [d for d in data if not d["birim_tutar"]]
    print("birim tutarı 0:", len(sifir))
    if sifir:
        print("örnek 0:", sifir[0]["name"], sifir[0]["item_code"], sifir[0]["qty"], sifir[0]["net_tutar"])
    sql = frappe.db.sql("""SELECT COUNT(*), ROUND(SUM(base_net_amount),2) FROM `tabPurchase Invoice Item` i
        JOIN `tabPurchase Invoice` p ON p.name=i.parent
        WHERE p.docstatus=1 AND p.posting_date BETWEEN '2026-10-01' AND '2026-11-12'""")[0]
    print("SQL kalem/net:", sql, "| rapor:", len(data), round(sum(d["net_tutar"] for d in data), 2))
    print("özet:", [(s["label"], s["value"]) for s in summary])
    # 6 kg kova örneği
    kova = [d for d in data if d["item_code"] == "AMB 0082"]
    if kova:
        k = kova[0]
        print("kova:", k["qty"], "x", k["birim_tutar"], "=", k["net_tutar"])
    # ürün filtresi
    c2, d2, m2, ch2, s2 = r.execute_script({"from_date": "2026-01-01", "to_date": "2026-11-12",
                                           "item_code": "AMB 0082"})
    print("AMB 0082 filtre satır:", len(d2), "| birim:", [x["birim_tutar"] for x in d2[:3]])
    return {}