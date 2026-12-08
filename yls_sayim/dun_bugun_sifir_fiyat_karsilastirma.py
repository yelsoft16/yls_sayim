from collections import defaultdict
from datetime import datetime

import frappe
from openpyxl import load_workbook


SNAPSHOT_PATH = "/home/frappe/frappe-bench/sites/furisan.local/private/files/mamul_disi_sifir_birim_fiyatli_stoklar.xlsx"


def number(value):
    return float(value or 0)


def load_yesterday():
    wb = load_workbook(SNAPSHOT_PATH, data_only=True, read_only=True)
    ws = wb["Mamul Dışı 0 TL Stoklar"]
    # Export format: group, code, name, warehouse, uom, qty, rate, value, status
    rows = []
    for values in ws.iter_rows(min_row=5, values_only=True):
        if not values or not values[1]:
            continue
        rows.append({
            "item_group": values[0],
            "item_code": values[1],
            "item_name": values[2],
            "warehouse": values[3],
            "stock_uom": values[4],
            "actual_qty": number(values[5]),
            "valuation_rate": number(values[6]),
            "stock_value": number(values[7]),
        })
    return rows


def execute():
    yesterday = load_yesterday()
    yesterday_keys = {(r["item_code"], r["warehouse"]): r for r in yesterday}

    today_rows = frappe.db.sql(
        """
        SELECT
            b.item_code,
            i.item_name,
            i.item_group,
            i.stock_uom,
            b.warehouse,
            b.actual_qty,
            b.valuation_rate,
            b.stock_value
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE i.disabled = 0
          AND b.item_code IN %(item_codes)s
        ORDER BY i.item_group, b.item_code, b.warehouse
        """,
        {"item_codes": tuple(sorted({r["item_code"] for r in yesterday}))},
        as_dict=True,
    )
    today_map = {(r.item_code, r.warehouse): r for r in today_rows}

    categories = defaultdict(list)
    for key, old in yesterday_keys.items():
        new = today_map.get(key)
        if new is None:
            categories["Kayıt/depo artık yok"].append((old, None))
        elif number(new.actual_qty) <= 0:
            categories["Stok kalmadı"].append((old, new))
        elif number(new.valuation_rate) == 0:
            categories["Hâlâ 0,00 TL"].append((old, new))
        else:
            categories["Birim fiyat oluştu"].append((old, new))

    # Dünkü listede yokken bugün aynı gruplarda 0 TL olanları da izler;
    # ancak 'dünkü listedekiler' cevabının oranlarına katmaz.
    yesterday_codes = {r["item_code"] for r in yesterday}
    today_new_zero = frappe.db.sql(
        """
        SELECT
            b.item_code, i.item_name, i.item_group, i.stock_uom,
            b.warehouse, b.actual_qty, b.valuation_rate, b.stock_value
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty > 0
          AND COALESCE(b.valuation_rate, 0) = 0
          AND i.disabled = 0
          AND i.item_group IN ('AMBALAJ', 'HAMMADDE', 'YARDIMCI MALZEME', 'YARI MAMÜL')
          AND b.item_code NOT IN %(yesterday_codes)s
        ORDER BY i.item_group, b.item_code, b.warehouse
        """,
        {"yesterday_codes": tuple(sorted(yesterday_codes))},
        as_dict=True,
    )

    print("# DÜN–BUGÜN: MAMUL DIŞI 0,00 TL STOK KONTROLÜ")
    print(f"**Dünkü kaynak liste:** `{SNAPSHOT_PATH}`")
    print(f"**Kontrol zamanı:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    print("## DÜNKÜ 85 KALEMİN BUGÜNKÜ DURUMU")
    print("| Durum | Depo Kaydı | Farklı Ürün |")
    print("|---|---:|---:|")
    for label in ("Hâlâ 0,00 TL", "Birim fiyat oluştu", "Stok kalmadı", "Kayıt/depo artık yok"):
        rows = categories[label]
        print(f"| {label} | {len(rows)} | {len({old['item_code'] for old, new in rows})} |")

    print("\n## GRUP BAZINDA SONUÇ")
    print("| Ürün Grubu | Dünkü Kayıt | Hâlâ 0,00 TL | Birim Fiyat Oluştu | Stok Kalmadı / Kayıt Yok |")
    print("|---|---:|---:|---:|---:|")
    groups = sorted({r["item_group"] for r in yesterday})
    for group in groups:
        old_count = sum(1 for r in yesterday if r["item_group"] == group)
        still = sum(1 for old, new in categories["Hâlâ 0,00 TL"] if old["item_group"] == group)
        valued = sum(1 for old, new in categories["Birim fiyat oluştu"] if old["item_group"] == group)
        missing = sum(1 for old, new in categories["Stok kalmadı"] + categories["Kayıt/depo artık yok"] if old["item_group"] == group)
        print(f"| {group} | {old_count} | {still} | {valued} | {missing} |")

    print("\n## BİRİM FİYATI OLUŞAN KALEMLER")
    print("| Ürün Grubu | Ürün Kodu - Ürün Adı | Depo | Dünkü Stok | Bugünkü Stok | Bugünkü Birim Fiyat | Bugünkü Stok Değeri |")
    print("|---|---|---|---:|---:|---:|---:|")
    valued_rows = categories["Birim fiyat oluştu"]
    if not valued_rows:
        print("| - | - | - | - | - | - | - |")
    for old, new in valued_rows:
        print(f"| {old['item_group']} | {old['item_code']} - {old['item_name']} | {old['warehouse']} | {old['actual_qty']:,.2f} {old['stock_uom']} | {number(new.actual_qty):,.2f} {new.stock_uom} | {number(new.valuation_rate):,.4f} TL | {number(new.stock_value):,.2f} TL |")

    print("\n## DÜNKÜ LİSTEDE OLUP STOKSUZ/KAYITSIZ OLANLAR")
    print("| Durum | Ürün Grubu | Ürün Kodu - Ürün Adı | Depo | Dünkü Stok | Bugünkü Stok | Bugünkü Birim Fiyat |")
    print("|---|---|---|---|---:|---:|---:|")
    no_stock_rows = categories["Stok kalmadı"] + categories["Kayıt/depo artık yok"]
    if not no_stock_rows:
        print("| - | - | - | - | - | - | - |")
    for old, new in no_stock_rows:
        if new:
            current = f"{number(new.actual_qty):,.2f} {new.stock_uom}"
            rate = f"{number(new.valuation_rate):,.4f} TL"
        else:
            current, rate = "-", "-"
        status = "Stok kalmadı" if new else "Kayıt/depo artık yok"
        print(f"| {status} | {old['item_group']} | {old['item_code']} - {old['item_name']} | {old['warehouse']} | {old['actual_qty']:,.2f} {old['stock_uom']} | {current} | {rate} |")

    print("\n## BUGÜN YENİ 0,00 TL GÖRÜNEN (DÜNKÜ LİSTEDE YOK) KALEMLER")
    print("| Ürün Grubu | Ürün Kodu - Ürün Adı | Depo | Mevcut Stok | Birim Fiyat |")
    print("|---|---|---|---:|---:|")
    if not today_new_zero:
        print("| - | - | - | - | - |")
    for row in today_new_zero:
        print(f"| {row.item_group} | {row.item_code} - {row.item_name} | {row.warehouse} | {number(row.actual_qty):,.2f} {row.stock_uom} | {number(row.valuation_rate):,.4f} TL |")

    return {
        "dunku_kayit": len(yesterday),
        "hala_sifir": len(categories["Hâlâ 0,00 TL"]),
        "fiyat_olusan": len(categories["Birim fiyat oluştu"]),
        "stok_kalmayan": len(categories["Stok kalmadı"]) + len(categories["Kayıt/depo artık yok"]),
        "yeni_sifir": len(today_new_zero),
    }
