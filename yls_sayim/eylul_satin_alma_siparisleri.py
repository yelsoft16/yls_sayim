import json

import frappe

OUT = "/tmp/eylul_satin_alma_siparisleri.json"


def execute():
    rows = frappe.db.sql(
        """
        SELECT po.name AS siparis, po.transaction_date, po.creation, po.docstatus, po.status,
               po.supplier, po.supplier_name, po.company, po.currency,
               po.base_net_total, po.base_total_taxes_and_charges, po.base_grand_total,
               po.per_received, po.per_billed, po.set_warehouse
        FROM `tabPurchase Order` po
        WHERE po.transaction_date >= '2026-09-01' AND po.transaction_date <= '2026-09-30'
        ORDER BY po.transaction_date, po.name
        """,
        as_dict=True,
    )
    print(f"## EYLÜL 2026 SATIN ALMA SİPARİŞLERİ (transaction_date): {len(rows)}")
    print("| Sipariş | Tarih | Oluşturma | Durum | Tedarikçi | Kalem | KDV Hariç | KDV Dahil | Teslim % | Fatura % |")
    print("|---|---|---|---|---|---:|---:|---:|---:|---:|")
    detay = []
    for r in rows:
        items = frappe.db.sql(
            """
            SELECT item_code, item_name, qty, uom, base_rate, base_net_amount
            FROM `tabPurchase Order Item` WHERE parent = %s ORDER BY idx
            """,
            r["siparis"],
            as_dict=True,
        )
        durum = {0: "Taslak", 1: "Onaylı", 2: "İptal"}.get(r["docstatus"], str(r["docstatus"]))
        print(f"| {r['siparis']} | {r['transaction_date']} | {str(r['creation'])[:16]} | {durum} | {r['supplier_name']} | {len(items)} | {float(r['base_net_total'] or 0):,.2f} | {float(r['base_grand_total'] or 0):,.2f} | {float(r['per_received'] or 0):.1f} | {float(r['per_billed'] or 0):.1f} |")
        detay.append({**{k: str(v) for k, v in r.items()},
                      "durum": durum,
                      "kalemler": [{k: (str(v) if v is not None else None) for k, v in i.items()} for i in items]})
    json.dump(detay, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    # Özet
    aktif = [d for d in detay if d["durum"] != "İptal"]
    print(f"\nÖZET: {len(detay)} sipariş (onaylı: {sum(1 for d in detay if d['durum'] == 'Onaylı')}, taslak: {sum(1 for d in detay if d['durum'] == 'Taslak')}, iptal: {sum(1 for d in detay if d['durum'] == 'İptal')})")
    print(f"İptal hariç toplam KDV dahil: {sum(float(d['base_grand_total'] or 0) for d in aktif):,.2f} TL")
    # Kalem detayları
    print("\n## SİPARİŞ KALEMLERİ")
    for d in aktif:
        print(f"\n### {d['siparis']} | {d['transaction_date']} | {d['supplier_name']} | {d['durum']}")
        for i in d["kalemler"]:
            print(f"| {i['item_code']} - {i['item_name']} | {float(i['qty'] or 0):,.2f} {i['uom']} | {float(i['base_rate'] or 0):,.2f} | {float(i['base_net_amount'] or 0):,.2f} |")
    return {"siparis": len(detay)}