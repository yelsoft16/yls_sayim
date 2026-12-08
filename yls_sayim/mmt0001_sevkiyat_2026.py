import frappe
from decimal import Decimal


def d(v):
    return Decimal(str(v or 0))


def execute():
    start = "2026-05-01"
    print(f"KAPSAM|Onaylı Sevk İrsaliyeleri (Delivery Note)|{start} ve sonrası|MMT 0001 / MMT 00001 kod kontrolü")

    items = frappe.db.sql(
        """
        SELECT item_code, item_name, stock_uom, disabled
        FROM `tabItem`
        WHERE item_code IN ('MMT 0001', 'MMT 00001')
           OR item_code LIKE 'MMT 0000%'
        ORDER BY item_code
        """, as_dict=True)
    print("\nURUN_KONTROL|KOD|AD|STOK_BIRIM|PASIF")
    for r in items:
        print(f"{r.item_code}|{r.item_name}|{r.stock_uom}|{r.disabled}")

    rows = frappe.db.sql(
        """
        SELECT dn.name AS evrak, dn.posting_date AS tarih, dn.customer AS musteri,
               dn.is_return, dni.item_code, dni.item_name, dni.qty, dni.uom,
               dni.stock_qty, dni.stock_uom
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name = dni.parent
        WHERE dn.docstatus=1
          AND dn.posting_date >= %s
          AND dni.item_code IN ('MMT 0001', 'MMT 00001')
        ORDER BY dn.posting_date, dn.posting_time, dn.name, dni.idx
        """, (start,), as_dict=True)

    print("\nEVRAK|TARIH|MUSTERI|URUN|MIKTAR|BIRIM|STOK_MIKTAR|STOK_BIRIM|IADE")
    shipped = Decimal("0")
    returned = Decimal("0")
    stock_uoms = set()
    for r in rows:
        sqty = d(r.stock_qty)
        stock_uoms.add(r.stock_uom)
        if r.is_return:
            returned += sqty
        else:
            shipped += sqty
        print(f"{r.evrak}|{r.tarih}|{r.musteri}|{r.item_code} - {r.item_name}|{d(r.qty):.4f}|{r.uom}|{sqty:.4f}|{r.stock_uom}|{'Evet' if r.is_return else 'Hayır'}")

    print(f"\nOZET|ONAYLI_ÇIKIŞ|{shipped:.4f}|{', '.join(sorted(stock_uoms)) or '-'}")
    print(f"OZET|ONAYLI_IADE|{returned:.4f}|{', '.join(sorted(stock_uoms)) or '-'}")
    print(f"OZET|NET_SEVK|{(shipped-returned):.4f}|{', '.join(sorted(stock_uoms)) or '-'}")
    print(f"OZET|EVRAK_SATIRI|{len(rows)}")
