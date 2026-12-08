import frappe


def execute():
    # 1) AMB0017 / AMB 0017 ürün kartını bul
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE REPLACE(name, ' ', '') = 'AMB0017'
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## ÜRÜN KARTI")
    if not items:
        # benzer kartlar
        like = frappe.db.sql(
            """
            SELECT name, item_name, stock_uom, item_group, disabled
            FROM `tabItem`
            WHERE name LIKE 'AMB%17%' OR name LIKE 'AMB0017%'
            ORDER BY name
            """,
            as_dict=True,
        )
        print("Kod tam eşleşmedi. Benzer kartlar:")
        for it in like:
            print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled}")
        return {"kart": 0}
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled}")

    code = items[0].name
    # 2) Bu ürünün onaylı alış faturaları (en son önce)
    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date,
            pi.name AS fatura,
            pi.supplier,
            pi.supplier_name,
            pi.currency,
            pi.conversion_rate,
            pi.net_total,
            pi.base_net_total,
            pi.total_taxes_and_charges,
            pi.base_total_taxes_and_charges,
            pi.grand_total,
            pi.base_grand_total,
            pi.status,
            pi.creation,
            pi.bill_no,
            pii.item_code,
            pii.item_name,
            pii.qty,
            pii.stock_qty,
            pii.uom,
            pii.stock_uom,
            pii.rate,
            pii.base_rate,
            pii.amount,
            pii.base_net_amount,
            pii.purchase_receipt
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code = %(code)s
        ORDER BY pi.posting_date DESC, pi.creation DESC, pi.name DESC
        """,
        {"code": code},
        as_dict=True,
    )
    print(f"\n## TOPLAM ALIŞ FATURASI SATIRI: {len(rows)}")
    if not rows:
        print("Bu ürün için onaylı satın alma faturası bulunamadı.")
        return {"satir": 0}
    last = rows[0]
    print("\n## EN SON ALINAN FATURA")
    print(f"- Fatura tarihi: {last['posting_date']}")
    print(f"- Fatura no (ERPNext): {last['fatura']}")
    print(f"- Tedarikçi: {last['supplier_name'] or last['supplier']}")
    print(f"- Tedarikçi fatura no: {last['bill_no'] or '-'}")
    print(f"- Ürün: {last['item_code']} - {last['item_name']}")
    print(f"- Miktar: {float(last['stock_qty'] or last['qty'] or 0):,.2f} {last['stock_uom'] or last['uom']}")
    print(f"- Birim fiyat (KDV hariç): {float(last['base_rate'] or 0):,.2f} {last['currency']}")
    print(f"- Satır toplamı (KDV hariç): {float(last['base_net_amount'] or 0):,.2f} TL")
    print(f"- Fatura net: {float(last['base_net_total'] or 0):,.2f} TL")
    print(f"- KDV: {float(last['base_total_taxes_and_charges'] or 0):,.2f} TL")
    print(f"- KDV dahil genel toplam: {float(last['base_grand_total'] or 0):,.2f} TL")
    print(f"- Durum: {last['status']}")
    print(f"- İrsaliye (PR): {last['purchase_receipt'] or '-'}")
    print(f"- Sistem kayıt zamanı: {last['creation']}")

    # 3) Son 10 alım (kontrol için)
    print("\n## SON 10 ALIŞ (posting tarihine göre)")
    print("| Tarih | Fatura | Tedarikçi | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---:|---:|")
    for r in rows[:10]:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name'] or r['supplier']} | {float(r['stock_qty'] or r['qty'] or 0):,.2f} {r['stock_uom'] or r['uom']} | {float(r['base_rate'] or 0):,.2f} | {float(r['base_net_amount'] or 0):,.2f} |")
    return {"kart": code, "satir": len(rows), "son": last["fatura"]}