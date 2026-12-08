import frappe
from collections import defaultdict


def norm(value):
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
    # Önce stok kartlarından "şeftali konserve" mamullerini saptarız.
    items = frappe.db.sql(
        """
        SELECT name AS item_code, item_name, stock_uom, item_group
        FROM `tabItem`
        WHERE disabled = 0
        ORDER BY name
        """,
        as_dict=True,
    )
    products = [
        item for item in items
        if "seftali" in norm(f"{item.item_code} {item.item_name}")
        and "konserve" in norm(f"{item.item_code} {item.item_name}")
        and norm(item.item_group) in ("mamul", "finished good")
    ]
    product_codes = tuple(p.item_code for p in products)

    print("# ÜRETİLEN ŞEFTALİ KONSERVE ÜRÜNLERİ")
    print("**Kaynak:** Onaylı `Stock Entry` / `Manufacture` belgelerinin hedef ambara giren çıktı satırları (`t_warehouse`).")
    print("**Not:** Satın alma, satış, stok transferi ve yarı mamul hareketleri üretim olarak alınmaz.\n")

    print("## ŞEFTALİ KONSERVE MAMUL KARTLARI")
    print("| Ürün Kodu - Ürün Adı | Stok Birimi | Ürün Grubu |")
    print("|---|---|---|")
    if products:
        for product in products:
            print(f"| {product.item_code} - {product.item_name} | {product.stock_uom or '-'} | {product.item_group or '-'} |")
    else:
        print("| - | Şeftali konserve mamul kartı bulunamadı. | - |")
        return {"urun": 0, "uretim_belgesi": 0, "toplam_miktar": 0}

    rows = frappe.db.sql(
        """
        SELECT
            se.posting_date AS uretim_tarihi,
            se.name AS stok_fisi,
            se.work_order,
            se.bom_no,
            se.purpose,
            se.stock_entry_type,
            sed.idx AS satir_no,
            sed.item_code,
            sed.item_name,
            sed.qty,
            sed.uom,
            sed.transfer_qty,
            sed.stock_uom,
            sed.t_warehouse,
            sed.serial_and_batch_bundle,
            sed.valuation_rate,
            sed.amount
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

    print("\n## ÜRETİM FİŞİ DETAYI")
    print("| Üretim Tarihi | Stok Fişi | İş Emri | Ürün Kodu - Ürün Adı | Stok Birimi | Üretilen Miktar | Hedef Depo | Parti Kaydı |")
    print("|---|---|---|---|---|---:|---|---|")
    for row in rows:
        print(
            f"| {row.uretim_tarihi} | {row.stok_fisi} | {row.work_order or '-'} | "
            f"{row.item_code} - {row.item_name} | {row.stock_uom or row.uom or '-'} | "
            f"{float(row.transfer_qty or row.qty or 0):,.2f} | {row.t_warehouse} | {row.serial_and_batch_bundle or '-'} |"
        )

    totals = defaultdict(lambda: {"qty": 0.0, "documents": set(), "first_date": None, "last_date": None, "uom": None})
    for row in rows:
        key = (row.item_code, row.item_name)
        data = totals[key]
        data["qty"] += float(row.transfer_qty or row.qty or 0)
        data["documents"].add(row.stok_fisi)
        data["uom"] = row.stock_uom or row.uom
        data["first_date"] = row.uretim_tarihi if data["first_date"] is None or row.uretim_tarihi < data["first_date"] else data["first_date"]
        data["last_date"] = row.uretim_tarihi if data["last_date"] is None or row.uretim_tarihi > data["last_date"] else data["last_date"]

    print("\n## ÜRÜN BAZINDA ÜRETİM TOPLAMI")
    print("| Ürün Kodu - Ürün Adı | Birim | Üretim Fişi | İlk Üretim | Son Üretim | Toplam Üretim |")
    print("|---|---|---:|---|---|---:|")
    grand = 0.0
    for (code, name), data in sorted(totals.items()):
        print(
            f"| {code} - {name} | {data['uom'] or '-'} | {len(data['documents'])} | "
            f"{data['first_date']} | {data['last_date']} | {data['qty']:,.2f} |"
        )
        grand += data["qty"]
    print(f"| **TOPLAM** |  | **{len(set(r.stok_fisi for r in rows))}** |  |  | **{grand:,.2f}** |")
    return {"urun": len(products), "uretim_belgesi": len(set(r.stok_fisi for r in rows)), "toplam_miktar": grand, "satir": len(rows)}
