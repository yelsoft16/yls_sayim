import frappe
from collections import defaultdict


def normalize(value):
    return (
        (value or "").lower()
        .replace("ı", "i")
        .replace("i̇", "i")
        .replace("ş", "s")
        .replace("ö", "o")
        .replace("ü", "u")
        .replace("ğ", "g")
        .replace("ç", "c")
    )


def execute():
    # Önce mamul grubundaki tüm şeftali kartları saptanır; ardından yalnız
    # Manufacture fişlerinde hedef depoya giren çıktılar üretim olarak sayılır.
    all_items = frappe.db.sql(
        """
        SELECT name AS item_code, item_name, stock_uom, item_group
        FROM `tabItem`
        WHERE disabled = 0
          AND item_group IN ('MAMÜL', 'Finished Good')
        ORDER BY name
        """,
        as_dict=True,
    )
    peach_items = [
        row for row in all_items
        if "seftali" in normalize(f"{row.item_code} {row.item_name}")
    ]
    item_codes = tuple(row.item_code for row in peach_items)

    if not item_codes:
        print("# ŞEFTALİ MAMUL ÜRETİMLERİ\nŞeftali mamul kartı bulunamadı.")
        return {"mamul_karti": 0, "uretilen_urun": 0, "uretim_fisi": 0}

    output_rows = frappe.db.sql(
        """
        SELECT
            se.posting_date AS uretim_tarihi,
            se.name AS stok_fisi,
            se.work_order,
            sed.item_code,
            sed.item_name,
            sed.transfer_qty AS miktar,
            sed.stock_uom,
            sed.t_warehouse,
            sed.serial_and_batch_bundle
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.purpose = 'Manufacture'
          AND sed.t_warehouse IS NOT NULL
          AND sed.t_warehouse != ''
          AND sed.item_code IN %(item_codes)s
        ORDER BY se.posting_date, se.name, sed.idx
        """,
        {"item_codes": item_codes},
        as_dict=True,
    )

    stats = defaultdict(lambda: {"qty": 0.0, "docs": set(), "first": None, "last": None, "uom": None})
    for row in output_rows:
        key = (row.item_code, row.item_name)
        stat = stats[key]
        stat["qty"] += float(row.miktar or 0)
        stat["docs"].add(row.stok_fisi)
        stat["uom"] = row.stock_uom
        stat["first"] = row.uretim_tarihi if stat["first"] is None or row.uretim_tarihi < stat["first"] else stat["first"]
        stat["last"] = row.uretim_tarihi if stat["last"] is None or row.uretim_tarihi > stat["last"] else stat["last"]

    print("# TÜM ÜRETİLEN ŞEFTALİ MAMULLERİ")
    print("**Kaynak:** Onaylı `Stock Entry` / `Manufacture` çıktı satırları (`t_warehouse`).")
    print("**Kapsam:** Mamul grubundaki adı şeftali içeren tüm ürün kartları; sadece üretim girişleri.\n")

    print("## ÜRÜN BAZINDA TOPLAM")
    print("| Ürün Kodu - Ürün Adı | Birim | Üretim Fişi | İlk Üretim | Son Üretim | Toplam Üretim |")
    print("|---|---|---:|---|---|---:|")
    grand_qty = 0.0
    produced_count = 0
    for item in peach_items:
        stat = stats.get((item.item_code, item.item_name))
        if stat:
            produced_count += 1
            grand_qty += stat["qty"]
            print(f"| {item.item_code} - {item.item_name} | {stat['uom'] or item.stock_uom or '-'} | {len(stat['docs'])} | {stat['first']} | {stat['last']} | {stat['qty']:,.2f} |")
        else:
            print(f"| {item.item_code} - {item.item_name} | {item.stock_uom or '-'} | 0 | - | - | 0.00 |")
    print(f"| **TOPLAM (üretilen)** |  | **{len(set(row.stok_fisi for row in output_rows))}** |  |  | **{grand_qty:,.2f}** |")

    print("\n## ÜRETİM FİŞLERİ")
    print("| Tarih | Stok Fişi | İş Emri | Ürün Kodu - Ürün Adı | Birim | Üretim Miktarı | Hedef Depo | Parti Kaydı |")
    print("|---|---|---|---|---|---:|---|---|")
    for row in output_rows:
        print(f"| {row.uretim_tarihi} | {row.stok_fisi} | {row.work_order or '-'} | {row.item_code} - {row.item_name} | {row.stock_uom or '-'} | {float(row.miktar or 0):,.2f} | {row.t_warehouse} | {row.serial_and_batch_bundle or '-'} |")

    return {
        "mamul_karti": len(peach_items),
        "uretilen_urun": produced_count,
        "uretim_fisi": len(set(row.stok_fisi for row in output_rows)),
        "toplam_adet": grand_qty,
    }
