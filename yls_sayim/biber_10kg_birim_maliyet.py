import frappe


def num(v):
    return float(v or 0)


def execute():
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS stok_fisi, se.work_order,
               sed.item_code, sed.transfer_qty, sed.basic_rate, sed.basic_amount
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
          AND sed.item_code = 'MMB 0007'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date, se.name
        """,
        as_dict=True,
    )
    print("## 10 KG (MMB 0007) ÜRETİM FİŞLERİ VE BİRİM MALİYETLERİ")
    print("| Tarih | Fiş | Adet | Birim Maliyet (TL/ADET) | Çıktı Değeri (TL) |")
    print("|---|---|---:|---:|---:|")
    tq = tv = 0.0
    for r in rows:
        q = num(r["transfer_qty"])
        v = num(r["basic_amount"])
        tq += q
        tv += v
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {q:,.2f} | {num(r['basic_rate']):,.4f} | {v:,.2f} |")
    print(f"\nTOPLAM: {tq:,.2f} ADET | {tv:,.2f} TL | AĞIRLIKLI BİRİM: {tv/tq if tq else 0:,.4f} TL/ADET")

    # Son fişin girdi detayı (örnek maliyet yapısı)
    son = rows[-1]
    print(f"\n## SON FİŞ GİRDİ DETAYI: {son['stok_fisi']} ({son['posting_date']})")
    girdi = frappe.db.sql(
        """
        SELECT item_code, item_name, transfer_qty, stock_uom, basic_rate, basic_amount
        FROM `tabStock Entry Detail`
        WHERE parent = %s AND s_warehouse IS NOT NULL AND s_warehouse != ''
        ORDER BY idx
        """,
        son["stok_fisi"],
        as_dict=True,
    )
    print("| Girdi | Miktar | Birim Fiyat | Değer |")
    print("|---|---|---:|---:|")
    for g in girdi:
        print(f"| {g['item_code']} - {g['item_name']} | {num(g['transfer_qty']):,.2f} {g['stock_uom']} | {num(g['basic_rate']):,.4f} | {num(g['basic_amount']):,.2f} |")
    return {"fis": len(rows)}