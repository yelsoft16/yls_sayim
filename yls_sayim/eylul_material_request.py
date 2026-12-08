import json

import frappe

OUT = "/tmp/eylul_material_request.json"


def execute():
    genel = frappe.db.sql(
        """
        SELECT COUNT(*) toplam, MIN(transaction_date) ilk, MAX(transaction_date) son,
               MAX(DATE(creation)) son_kayit
        FROM `tabMaterial Request`
        """,
        as_dict=True,
    )[0]
    print("## MALZEME TALEBİ GENEL DURUM")
    print(f"- Toplam kayıt: {genel['toplam']} | İlk tarih: {genel['ilk']} | Son tarih: {genel['son']} | Son kayıt: {genel['son_kayit']}")

    print("\n## AYLIK DAĞILIM (transaction_date)")
    ay = frappe.db.sql(
        """
        SELECT DATE_FORMAT(transaction_date, '%Y-%m') ay, COUNT(*) adet, SUM(base_grand_total) tutar
        FROM `tabMaterial Request` GROUP BY 1 ORDER BY 1 DESC LIMIT 18
        """,
        as_dict=True,
    )
    for a in ay:
        print(f"| {a['ay']} | {a['adet']} | {float(a['tutar'] or 0):,.2f} |")

    rows = frappe.db.sql(
        """
        SELECT mr.name AS talep, mr.transaction_date, DATE(mr.creation) kayit, mr.creation, mr.docstatus,
               mr.status, mr.material_request_type, mr.company, mr.set_warehouse,
               mr.base_net_total, mr.base_grand_total, mr.per_ordered
        FROM `tabMaterial Request` mr
        WHERE mr.transaction_date >= '2026-09-01' AND mr.transaction_date <= '2026-09-30'
        ORDER BY mr.transaction_date, mr.name
        """,
        as_dict=True,
    )
    print(f"\n## EYLÜL 2026 MALZEME TALEPLERİ (transaction_date): {len(rows)}")
    detay = []
    durum_map = {0: "Taslak", 1: "Onaylı", 2: "İptal"}
    print("| Talep | Tarih | Kayıt | Durum | Tür | Depo | Kalem | KDV Hariç | Sipariş % |")
    print("|---|---|---|---|---|---|---:|---:|---:|")
    for r in rows:
        items = frappe.db.sql(
            """
            SELECT item_code, item_name, qty, uom, warehouse, schedule_date, ordered_qty
            FROM `tabMaterial Request Item` WHERE parent = %s ORDER BY idx
            """,
            r["talep"],
            as_dict=True,
        )
        durum = durum_map.get(r["docstatus"], str(r["docstatus"]))
        print(f"| {r['talep']} | {r['transaction_date']} | {str(r['creation'])[:16]} | {durum} | {r['material_request_type']} | {r['set_warehouse'] or '-'} | {len(items)} | {float(r['base_net_total'] or 0):,.2f} | {float(r['per_ordered'] or 0):.1f} |")
        detay.append({**{k: (str(v) if v is not None else None) for k, v in r.items()}, "durum": durum,
                      "kalemler": [{k: (str(v) if v is not None else None) for k, v in i.items()} for i in items]})
    json.dump(detay, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print("\n## TALEP KALEMLERİ")
    for d in detay:
        print(f"\n### {d['talep']} | {d['transaction_date']} | {d['durum']} | {d['material_request_type']}")
        for i in d["kalemler"]:
            print(f"| {i['item_code']} - {i['item_name']} | {float(i['qty'] or 0):,.2f} {i['uom']} | depo={i['warehouse']} | ihtiyaç={i['schedule_date']} | sipariş edilen={float(i['ordered_qty'] or 0):,.2f} |")
    return {"talep": len(detay)}