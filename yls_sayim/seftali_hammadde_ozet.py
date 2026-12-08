import frappe
from collections import defaultdict

DATE_FROM = "2026-07-01"
DATE_TO = "2026-08-22"


def norm(v):
    return (
        (v or "")
        .lower()
        .replace("\u0131", "i")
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
    # HAMMADDE grubundaki şeftali kartları
    hm = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom FROM `tabItem` WHERE item_group = 'HAMMADDE'
        """,
        as_dict=True,
    )
    peach = [r for r in hm if "seftali" in norm(r.name) or "seftali" in norm(r.item_name)]
    codes = tuple(sorted({r.name for r in peach}))
    print("### HAMMADDE GRUBU ŞEFTALİ KARTLARI")
    for r in peach:
        print(f"  {r.name} | {r.item_name} | {r.stock_uom}")

    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date, pi.name AS fatura, pi.supplier_name,
            pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total,
            pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
            pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1
          AND pi.posting_date >= %(d1)s AND pi.posting_date <= %(d2)s
          AND pii.item_code IN %(codes)s
        ORDER BY pi.posting_date, pi.name
        """,
        {"d1": DATE_FROM, "d2": DATE_TO, "codes": codes},
        as_dict=True,
    )
    qty = defaultdict(float)
    inv = {}
    row_net = 0.0
    for r in rows:
        qty[r["stock_uom"]] += num(r["stock_qty"])
        row_net += num(r["base_net_amount"])
        inv.setdefault(r["fatura"], {"tarih": r["posting_date"], "supplier": r["supplier_name"], "net": num(r["base_net_total"]), "kdv": num(r["base_total_taxes_and_charges"]), "grand": num(r["base_grand_total"])})["item"] = r["item_code"]
    kdv = sum(d["kdv"] for d in inv.values())
    grand = sum(d["grand"] for d in inv.values())
    print("\n~HAMMADDE_SATIR_SAYISI:", len(rows))
    print("~HAMMADDE_FATURA_SAYISI:", len(inv))
    print("~MIKTAR:")
    for uom, q in sorted(qty.items()):
        print(f"  {q:,.2f} {uom}")
    print("~SATIR_KDVHARIC(base_net_amount):", f"{row_net:,.2f} TL")
    print("~FATURA_KDV:", f"{kdv:,.2f} TL")
    print("~FATURA_KDVDAHIL:", f"{grand:,.2f} TL")
    print("~FATURALAR:")
    for name in sorted(inv):
        d = inv[name]
        print(f"  {d['tarih']} | {name} | {d['supplier']} | {d['item']} | net={d['net']:,.2f} | kdv={d['kdv']:,.2f} | dahil={d['grand']:,.2f}")
    return {"fatura": len(inv), "kdv_haric": row_net, "kdv": kdv, "kdv_dahil": grand}