import frappe
from collections import defaultdict


def execute():
    product_codes = ("MMŞ 0001", "MMŞ 0005", "MMŞ 0008", "MMŞ 0011")
    rows = frappe.db.sql(
        """
        SELECT
            se.posting_date AS uretim_tarihi,
            se.name AS stok_fisi,
            se.work_order,
            sed.item_code,
            sed.item_name,
            sed.transfer_qty AS adet,
            sed.stock_uom,
            sed.t_warehouse,
            sed.serial_and_batch_bundle AS parti_kaydi
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.purpose = 'Manufacture'
          AND sed.t_warehouse IS NOT NULL
          AND sed.t_warehouse != ''
          AND sed.item_code IN %(product_codes)s
        ORDER BY se.posting_date, se.name, sed.idx
        """,
        {"product_codes": product_codes},
        as_dict=True,
    )

    print("# ŞEFTALİ KONSERVE ÜRETİMLERİ")
    print("**Kaynak:** Onaylı `Manufacture` stok fişlerinin hedef depoya giren mamul çıktı satırları.")
    print("**Birim:** ADET; KG dönüşümü yapılmamıştır.\n")

    print("## ÜRETİM FİŞİ DETAYI")
    print("| Tarih | Stok Fişi | İş Emri | Ürün Kodu - Ürün Adı | Birim | Üretim | Hedef Depo | Parti Kaydı |")
    print("|---|---|---|---|---|---:|---|---|")
    for row in rows:
        print(
            f"| {row.uretim_tarihi} | {row.stok_fisi} | {row.work_order or '-'} | "
            f"{row.item_code} - {row.item_name} | {row.stock_uom or '-'} | {float(row.adet or 0):,.2f} | "
            f"{row.t_warehouse or '-'} | {row.parti_kaydi or '-'} |"
        )

    stats = defaultdict(lambda: {"qty": 0.0, "docs": set(), "first": None, "last": None, "uom": None})
    for row in rows:
        key = (row.item_code, row.item_name)
        d = stats[key]
        d["qty"] += float(row.adet or 0)
        d["docs"].add(row.stok_fisi)
        d["uom"] = row.stock_uom
        d["first"] = row.uretim_tarihi if d["first"] is None or row.uretim_tarihi < d["first"] else d["first"]
        d["last"] = row.uretim_tarihi if d["last"] is None or row.uretim_tarihi > d["last"] else d["last"]

    print("\n## ÜRÜN BAZINDA TOPLAM")
    print("| Ürün Kodu - Ürün Adı | Birim | Fiş | İlk Üretim | Son Üretim | Toplam Üretim |")
    print("|---|---|---:|---|---|---:|")
    grand = 0.0
    for (code, name), d in sorted(stats.items()):
        print(f"| {code} - {name} | {d['uom'] or '-'} | {len(d['docs'])} | {d['first']} | {d['last']} | {d['qty']:,.2f} |")
        grand += d["qty"]
    print(f"| **TOPLAM** | **ADET** | **{len(set(r.stok_fisi for r in rows))}** |  |  | **{grand:,.2f}** |")
    return {"fis": len(set(r.stok_fisi for r in rows)), "adet": grand, "satir": len(rows)}
