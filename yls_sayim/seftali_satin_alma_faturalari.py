import frappe
from collections import defaultdict

DATE_FROM = "2026-07-27"
DATE_TO = "2026-08-22"


def normalize(value):
    return (
        (value or "")
        .lower()
        .replace("ı", "i")
        .replace("i\u0307", "i")
        .replace("\u015f", "s")
        .replace("\u00f6", "o")
        .replace("\u00fc", "u")
        .replace("\u011f", "g")
        .replace("\u00e7", "c")
    )


def num(v):
    return float(v or 0)


def execute():
    # 1) "şeftali" geçen tüm ürün kartlarını topla (kod veya ad)
    all_items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE name LIKE '%Ş%' OR item_name LIKE '%Ş%'
        ORDER BY name
        """,
        as_dict=True,
    )
    peach = [it for it in all_items if "seftali" in normalize(it.name) or "seftali" in normalize(it.item_name)]
    codes = {it.name for it in peach}
    print("## ŞEFTALİ İÇEREN ÜRÜN KARTLARI")
    print("| Item Code | Item Name | Stock UOM | Ürün Grubu |")
    print("|---|---|---|---|")
    for it in sorted(peach, key=lambda x: x.name):
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} |")

    if not codes:
        print("Şeftali içeren ürün kartı bulunamadı.")
        return {"kart": 0}

    # 2) Bu kartlara ait onaylı Purchase Invoice satırları
    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date,
            pi.name AS fatura,
            pi.supplier,
            pi.supplier_name,
            pi.net_total,
            pi.base_net_total,
            pi.total_taxes_and_charges,
            pi.base_total_taxes_and_charges,
            pi.grand_total,
            pi.base_grand_total,
            pi.currency,
            pi.conversion_rate,
            pi.status,
            pi_item.item_code,
            pi_item.item_name,
            pi_item.stock_qty,
            pi_item.qty,
            pi_item.stock_uom,
            pi_item.uom,
            pi_item.rate,
            pi_item.base_rate,
            pi_item.amount,
            pi_item.base_net_amount
        FROM `tabPurchase Invoice Item` pi_item
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pi_item.parent
        WHERE pi.docstatus = 1
          AND pi.posting_date >= %(d1)s AND pi.posting_date <= %(d2)s
          AND pi_item.item_code IN %(codes)s
        ORDER BY pi.posting_date, pi.name, pi_item.idx
        """,
        {"d1": DATE_FROM, "d2": DATE_TO, "codes": tuple(sorted(codes))},
        as_dict=True,
    )

    print(f"\n## BULUNAN SATIR: {len(rows)} | FARKLI FATURA: {len({r['fatura'] for r in rows})}")

    # KDV hariç: base_net_amount (şeftali satırı). Para birimi TL kabul edilir; farklı ise conversion_rate ile base kullanılır.
    kdv_haric_row = sum(num(r["base_net_amount"]) for r in rows)

    # Fatura bazlı KDV ve KDV dahil (şeftali içeren faturalar)
    invoices = {}
    for r in rows:
        d = invoices.setdefault(r["fatura"], {"posting_date": r["posting_date"], "supplier": r["supplier_name"] or r["supplier"], "net": num(r["base_net_total"]), "kdv": num(r["base_total_taxes_and_charges"]), "grand": num(r["base_grand_total"])})
    kdv_total = sum(d["kdv"] for d in invoices.values())
    kdv_dahil_total = sum(d["grand"] for d in invoices.values())
    net_total_fatura = sum(d["net"] for d in invoices.values())

    # Miktar: stock_qty (Stock UOM). Ağırlık birimleri ayrı toplanır.
    qty_by_uom = defaultdict(float)
    for r in rows:
        qty_by_uom[r["stock_uom"]] += num(r["stock_qty"])

    print("\n## 1) TOPLAM ALINAN ŞEFTALİ MİKTARI")
    for uom, q in sorted(qty_by_uom.items()):
        print(f"- {q:,.2f} {uom}")
    print(f"\n## 2) KDV HARİÇ (şeftali satırları, base_net_amount): {kdv_haric_row:,.2f} TL")
    print(f"   (şeftali içeren faturaların net toplamı: {net_total_fatura:,.2f} TL)")
    print(f"## 3) KDV TOPLAMI (şeftali içeren faturalar): {kdv_total:,.2f} TL")
    print(f"## 4) KDV DAHİL TOPLAM (şeftali içeren faturalar): {kdv_dahil_total:,.2f} TL")
    print(f"## 5) BULUNAN SATIN ALMA FATURASI SAYISI: {len(invoices)}")

    print("\n## FATURA DETAYI")
    print("| Fatura Tarihi | Tedarikçi | Fatura No | ERPNext Ürün/Hammadde | Miktar | Birim | Birim Fiyat (KDV hariç) | Satır Toplamı (KDV hariç) |")
    print("|---|---|---|---|---|---|---:|---:|")
    for r in rows:
        print(
            f"| {r['posting_date']} | {r['supplier_name'] or r['supplier']} | {r['fatura']} | "
            f"{r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} | {r['stock_uom']} | "
            f"{num(r['base_rate']):,.2f} | {num(r['base_net_amount']):,.2f} |"
        )

    # Fatura bazlı özet
    print("\n## FATURA BAZLI ÖZET (KDV dahil tutarlar)")
    print("| Tarih | Fatura | Tedarikçi | Net | KDV | KDV Dahil |")
    print("|---|---|---|---:|---:|---:|")
    for name, d in sorted(invoices.items()):
        print(f"| {d['posting_date']} | {name} | {d['supplier']} | {d['net']:,.2f} | {d['kdv']:,.2f} | {d['grand']:,.2f} |")

    codes_list = ", ".join(sorted(codes))
    print(f"\n## İNCELENEN ÜRÜN KODLARI: {codes_list}")
    return {"kart": len(peach), "satir": len(rows), "fatura": len(invoices), "kdv_haric": kdv_haric_row, "kdv": kdv_total, "kdv_dahil": kdv_dahil_total}