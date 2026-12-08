import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            se.name AS stok_fisi,
            se.work_order,
            sed.item_code,
            sed.item_name,
            sed.transfer_qty AS adet,
            sed.stock_uom,
            sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.purpose = 'Manufacture'
          AND se.posting_date = '2026-07-28'
          AND sed.t_warehouse IS NOT NULL
          AND sed.t_warehouse != ''
          AND sed.item_code = 'MMŞ 0001'
        ORDER BY se.name, sed.idx
        """,
        as_dict=True,
    )
    print("| Tarih | Stok Fişi | İş Emri | Ürün Kodu - Ürün Adı | Birim | Üretim |")
    print("|---|---|---|---|---|---:|")
    for row in rows:
        print(
            f"| 2026-07-28 | {row.stok_fisi} | {row.work_order or '-'} | "
            f"{row.item_code} - {row.item_name} | {row.stock_uom} | {float(row.adet or 0):,.2f} |"
        )
    total = sum(float(row.adet or 0) for row in rows)
    print(f"| **TOPLAM** |  |  | **MMŞ 0001 - ŞEFTALİ KONSERVE 5/1 Kg TNK** | **ADET** | **{total:,.2f}** |")
    return {"tarih": "2026-07-28", "fatura_sayisi": len(rows), "adet": total}
